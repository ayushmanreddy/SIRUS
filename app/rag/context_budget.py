from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from app.rag.hierarchical_chunking import estimated_token_count
from app.rag.prompts import format_evidence_block
from app.rag.retrieval import RetrievedChunk


@dataclass(frozen=True)
class EvidenceSelection:
    chunks: list[RetrievedChunk]
    available_tokens: int
    used_tokens: int
    estimated_total_tokens: int
    token_count_exact: bool = False


def select_evidence(
    question: str,
    chunks: Sequence[RetrievedChunk],
    *,
    model_context_tokens: int,
    system_reserve_tokens: int,
    question_reserve_tokens: int,
    generation_reserve_tokens: int,
    evidence_overhead_tokens: int,
) -> EvidenceSelection:
    """Keep the highest-ranked non-overlapping evidence within an estimated budget."""
    available = max(
        0,
        model_context_tokens
        - system_reserve_tokens
        - max(question_reserve_tokens, estimated_token_count(question))
        - generation_reserve_tokens,
    )
    selected: list[RetrievedChunk] = []
    used = 0
    seen_ids: set[str] = set()
    for chunk in sorted(chunks, key=lambda item: (-item.score, item.citation_id, item.chunk_id)):
        if chunk.chunk_id in seen_ids or any(_overlaps(chunk, prior) for prior in selected):
            continue
        cost = _chunk_cost(chunk, evidence_overhead_tokens)
        if cost > available - used:
            continue
        selected.append(chunk)
        seen_ids.add(chunk.chunk_id)
        used += cost
    return EvidenceSelection(selected, available, used, model_context_tokens - available + used)


def unbudgeted_evidence_selection(
    question: str,
    chunks: Sequence[RetrievedChunk],
    *,
    model_context_tokens: int,
    system_reserve_tokens: int,
    question_reserve_tokens: int,
    generation_reserve_tokens: int,
    evidence_overhead_tokens: int,
) -> EvidenceSelection:
    selected = list(chunks)
    used = sum(_chunk_cost(chunk, evidence_overhead_tokens) for chunk in selected)
    reserved = model_context_tokens - max(
        0,
        model_context_tokens - system_reserve_tokens - max(question_reserve_tokens, estimated_token_count(question)) - generation_reserve_tokens,
    )
    return EvidenceSelection(selected, 0, used, reserved + used)


def _chunk_cost(chunk: RetrievedChunk, evidence_overhead_tokens: int) -> int:
    # Counts citation and provenance framing, not just source text.
    return estimated_token_count(format_evidence_block(chunk) + "\n\n") + evidence_overhead_tokens


def _overlaps(candidate: RetrievedChunk, selected: RetrievedChunk) -> bool:
    if candidate.document_id != selected.document_id:
        return False
    candidate_words = set(candidate.content.lower().split())
    selected_words = set(selected.content.lower().split())
    if not candidate_words or not selected_words:
        return False
    return len(candidate_words & selected_words) / min(len(candidate_words), len(selected_words)) >= 0.8
