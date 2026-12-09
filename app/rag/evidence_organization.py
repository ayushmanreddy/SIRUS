from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Sequence

from app.rag.retrieval import RetrievedChunk


@dataclass(frozen=True)
class EvidenceOrganization:
    chunks: list[RetrievedChunk]
    duplicates: dict[int, int]
    conflicts: dict[int, tuple[int, ...]]


def organize_evidence(chunks: Sequence[RetrievedChunk]) -> EvidenceOrganization:
    """Order selected evidence by document/section and flag deterministic relationships."""
    ordered = sorted(chunks, key=lambda chunk: (
        chunk.document_name.casefold(), chunk.document_id, chunk.section_path,
        chunk.page_number is None, chunk.page_number or 0, chunk.chunk_index is None,
        chunk.chunk_index or 0, chunk.citation_id,
    ))
    duplicates: dict[int, int] = {}
    conflicts: dict[int, set[int]] = {}
    for index, chunk in enumerate(ordered):
        for prior in ordered[:index]:
            if prior.citation_id in duplicates:
                continue
            if _normalized(chunk.content) == _normalized(prior.content):
                duplicates[chunk.citation_id] = prior.citation_id
                break
            elif _potentially_conflicts(chunk.content, prior.content):
                conflicts.setdefault(chunk.citation_id, set()).add(prior.citation_id)
                conflicts.setdefault(prior.citation_id, set()).add(chunk.citation_id)
    return EvidenceOrganization(ordered, duplicates, {
        citation: tuple(sorted(related)) for citation, related in conflicts.items()
    })


def _normalized(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


def _potentially_conflicts(left: str, right: str) -> bool:
    left_tokens, right_tokens = _normalized(left).split(), _normalized(right).split()
    if not left_tokens or not right_tokens:
        return False
    left_without_numbers = [token for token in left_tokens if not token.isdigit()]
    right_without_numbers = [token for token in right_tokens if not token.isdigit()]
    if left_without_numbers == right_without_numbers and left_tokens != right_tokens:
        return True
    left_without_negation = [token for token in left_tokens if token != "not"]
    right_without_negation = [token for token in right_tokens if token != "not"]
    return left_without_negation == right_without_negation and ("not" in left_tokens) != ("not" in right_tokens)
