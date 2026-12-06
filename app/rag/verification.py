from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

from app.rag.retrieval import RetrievedChunk

_CITATION = re.compile(r"\[(\d+)\]")


@dataclass(frozen=True)
class ClaimVerification:
    text: str
    citation_ids: list[int]
    status: str
    provenance_valid: bool
    semantic_verified: bool = False


def verify_claims(answer: str, evidence: Sequence[RetrievedChunk]) -> list[ClaimVerification]:
    """Conservatively verify explicit answer claims against selected evidence only."""
    evidence_by_citation = {item.citation_id: item for item in evidence}
    claims: list[ClaimVerification] = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", answer.strip()):
        citation_ids = [int(value) for value in _CITATION.findall(sentence)]
        text = _CITATION.sub("", sentence).strip(" -:;\t")
        if not text:
            continue
        provenance_valid = bool(citation_ids) and all(
            citation in evidence_by_citation
            and evidence_by_citation[citation].document_id
            and evidence_by_citation[citation].document_name
            and evidence_by_citation[citation].chunk_id
            for citation in citation_ids
        )
        if not citation_ids:
            status = "unsupported"
        elif not provenance_valid:
            status = "unsupported"
        elif _supported(text, [evidence_by_citation[citation] for citation in citation_ids]):
            status = "supported"
        elif _contradicted(text, [evidence_by_citation[citation] for citation in citation_ids]):
            status = "contradicted"
        else:
            status = "unverifiable"
        claims.append(ClaimVerification(text, citation_ids, status, provenance_valid))
    return claims


def _normalized(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def _supported(claim: str, evidence: Sequence[RetrievedChunk]) -> bool:
    normalized = _normalized(claim)
    return bool(normalized) and any(normalized in _normalized(item.content) for item in evidence)


def _contradicted(claim: str, evidence: Sequence[RetrievedChunk]) -> bool:
    normalized = _normalized(claim)
    alternatives = {normalized.replace(" is ", " is not "), normalized.replace(" is not ", " is ")}
    return any(
        alternative in _normalized(item.content)
        for alternative in alternatives - {normalized}
        if alternative
        for item in evidence
    )
