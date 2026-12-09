from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Sequence

from app.rag.hierarchical_chunking import estimated_token_count
from app.rag.evidence_organization import organize_evidence
from app.rag.prompts import format_evidence_block
from app.rag.retrieval import RetrievedChunk


@dataclass(frozen=True)
class EvidenceSelection:
    chunks: list[RetrievedChunk]
    available_tokens: int
    used_tokens: int
    estimated_total_tokens: int
    token_count_exact: bool = False
    decisions: list[dict] = None


def select_evidence(
    question: str,
    chunks: Sequence[RetrievedChunk],
    *,
    model_context_tokens: int,
    system_reserve_tokens: int,
    question_reserve_tokens: int,
    generation_reserve_tokens: int,
    evidence_overhead_tokens: int,
    organize: bool = False,
    diversify_documents: bool = False,
    relevance_aware_diversification: bool = False,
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
    decisions: list[dict] = []
    pending = sorted(chunks, key=lambda item: (-item.score, item.citation_id, item.chunk_id))
    while pending:
        selected_documents = {item.document_id for item in selected}
        has_unseen_document = any(
            item.document_id not in selected_documents
            and (not relevance_aware_diversification or _question_overlap(question, item.content))
            for item in pending
        )
        pending.sort(key=lambda item: (
            diversify_documents and bool(selected) and has_unseen_document and item.document_id in selected_documents,
            -item.score, item.citation_id, item.chunk_id,
        ))
        chunk = pending.pop(0)
        if relevance_aware_diversification and selected and not _question_overlap(question, chunk.content):
            decisions.append(_decision(chunk, "rejected_irrelevant"))
            continue
        if chunk.chunk_id in seen_ids or any(_overlaps(chunk, prior) for prior in selected):
            decisions.append(_decision(chunk, "rejected_overlap"))
            continue
        cost = _chunk_cost(chunk, evidence_overhead_tokens)
        if cost > available - used:
            decisions.append(_decision(chunk, "rejected_budget"))
            continue
        selected.append(chunk)
        decisions.append(_decision(chunk, "selected"))
        seen_ids.add(chunk.chunk_id)
        used += cost
    while selected and _selection_cost(selected, evidence_overhead_tokens, organize=organize) > available:
        removed = selected.pop()
        decisions = [item for item in decisions if item["citation_id"] != removed.citation_id]
        decisions.append(_decision(removed, "rejected_organized_budget"))
    used = _selection_cost(selected, evidence_overhead_tokens, organize=organize)
    return EvidenceSelection(selected, available, used, model_context_tokens - available + used, decisions=decisions)


def unbudgeted_evidence_selection(
    question: str,
    chunks: Sequence[RetrievedChunk],
    *,
    model_context_tokens: int,
    system_reserve_tokens: int,
    question_reserve_tokens: int,
    generation_reserve_tokens: int,
    evidence_overhead_tokens: int,
    organize: bool = False,
) -> EvidenceSelection:
    selected = list(chunks)
    used = _selection_cost(selected, evidence_overhead_tokens, organize=organize)
    reserved = model_context_tokens - max(
        0,
        model_context_tokens - system_reserve_tokens - max(question_reserve_tokens, estimated_token_count(question)) - generation_reserve_tokens,
    )
    return EvidenceSelection(selected, 0, used, reserved + used, decisions=[_decision(chunk, "selected_unbudgeted") for chunk in selected])


def _decision(chunk: RetrievedChunk, reason: str) -> dict:
    return {"citation_id": chunk.citation_id, "document_id": chunk.document_id, "chunk_id": chunk.chunk_id, "score": chunk.score, "reason": reason}


def _chunk_cost(chunk: RetrievedChunk, evidence_overhead_tokens: int) -> int:
    # Counts citation and provenance framing, not just source text.
    return estimated_token_count(format_evidence_block(chunk) + "\n\n") + evidence_overhead_tokens


def _selection_cost(chunks: Sequence[RetrievedChunk], evidence_overhead_tokens: int, *, organize: bool) -> int:
    if not organize:
        return sum(_chunk_cost(chunk, evidence_overhead_tokens) for chunk in chunks)
    organization = organize_evidence(chunks)
    return sum(
        estimated_token_count(format_evidence_block(
            chunk,
            include_section=True,
            duplicate_of=organization.duplicates.get(chunk.citation_id),
            conflicts=organization.conflicts.get(chunk.citation_id, ()),
        ) + "\n\n") + evidence_overhead_tokens
        for chunk in organization.chunks
    )


def _overlaps(candidate: RetrievedChunk, selected: RetrievedChunk) -> bool:
    if candidate.document_id != selected.document_id:
        return False
    candidate_words = set(candidate.content.lower().split())
    selected_words = set(selected.content.lower().split())
    if not candidate_words or not selected_words:
        return False
    return len(candidate_words & selected_words) / min(len(candidate_words), len(selected_words)) >= 0.8


def _question_overlap(question: str, content: str) -> bool:
    terms = {term for term in re.findall(r"[a-z0-9]+", question.casefold()) if len(term) > 2}
    return bool(terms & set(re.findall(r"[a-z0-9]+", content.casefold())))
