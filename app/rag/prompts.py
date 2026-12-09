from __future__ import annotations

from typing import Protocol, Sequence

from app.rag.evidence_organization import organize_evidence

NO_EVIDENCE_ANSWER = (
    "I could not find enough information in the indexed documents to answer that question."
)

SYSTEM_PROMPT = f"""You are SIRUS, a private retrieval-augmented knowledge assistant.

Rules:
1. Answer ONLY from the EVIDENCE supplied by the user. The evidence was retrieved
   from the user's own documents.
2. Never invent document contents, names, numbers, or citations.
3. If the evidence is insufficient, reply exactly with:
   "{NO_EVIDENCE_ANSWER}"
4. Do not use general world knowledge to fill gaps. If you add interpretation,
   label it clearly as inference and explain what evidence supports it.
5. Cite evidence items inline using their bracketed numbers, for example [1].
6. Answer concisely. Do not repeat the evidence verbatim unless it is necessary.
"""

_CROSS_DOCUMENT_RULES = """\n7. Compare evidence across documents when needed. Cite each compared source directly;
   comparative claims must include citations for every source they describe.
8. Treat marked potential conflicts as unresolved unless the evidence itself establishes
   which statement applies. Never silently choose one source over another.
9. If evidence covers only part of the question, answer that part and explicitly state
   what is not established by the supplied evidence.
"""

_ATOMIC_CLAIM_RULES = """10. State one factual claim per sentence and put its citation immediately after that claim.
    Do not combine facts that require different sources or citations in one sentence.
11. Preserve supported duration and quantity meanings when paraphrasing; do not add
    qualifiers. If only part of a compound request is supported, state only that part.
"""


class EvidenceChunk(Protocol):
    citation_id: int
    document_name: str
    page_number: int | None
    chunk_id: str
    content: str
    section_path: tuple[str, ...]


def format_evidence_block(item: EvidenceChunk, *, include_section: bool = False, duplicate_of: int | None = None, conflicts: Sequence[int] = ()) -> str:
    page = f"page {item.page_number}" if item.page_number is not None else "page unknown"
    if not include_section:
        return f"[{item.citation_id}] source: {item.document_name} ({page}), chunk: {item.chunk_id}\n{item.content}"
    section = " > ".join(item.section_path) if item.section_path else "unsectioned"
    relationships = []
    if duplicate_of is not None:
        relationships.append(f"duplicate of [{duplicate_of}]")
    if conflicts:
        relationships.append("potential conflict with " + ", ".join(f"[{citation}]" for citation in conflicts))
    relationship_text = f", {'; '.join(relationships)}" if relationships else ""
    return f"[{item.citation_id}] source: {item.document_name} ({page}), chunk: {item.chunk_id}, section: {section}{relationship_text}\n{item.content}"


def build_rag_prompt(question: str, evidence: Sequence[EvidenceChunk], *, organize: bool = False, atomic_guidance: bool = True) -> tuple[str, str]:
    """Build the system and user prompts for a grounded answer.

    Prompt construction lives outside the API routes so it can be unit tested
    and changed without touching HTTP handling.
    """
    if organize:
        organization = organize_evidence(evidence)
        blocks = [format_evidence_block(
            item,
            include_section=True,
            duplicate_of=organization.duplicates.get(item.citation_id),
            conflicts=organization.conflicts.get(item.citation_id, ()),
        ) for item in organization.chunks]
    else:
        blocks = [format_evidence_block(item) for item in evidence]

    evidence_text = "\n\n".join(blocks) if blocks else "(no evidence retrieved)"
    user_prompt = (
        f"EVIDENCE:\n{evidence_text}\n\n"
        f"QUESTION:\n{question.strip()}\n\n"
        "Answer using only the evidence above and include inline citations like [1]."
    )
    rules = _CROSS_DOCUMENT_RULES if organize else ""
    if organize and atomic_guidance:
        rules += _ATOMIC_CLAIM_RULES
    return SYSTEM_PROMPT + rules, user_prompt


def is_insufficient_answer(answer: str) -> bool:
    """Detect the model's explicit no-evidence response."""
    lowered = " ".join(answer.lower().split())
    markers = (
        "could not find enough information",
        "cannot find enough information",
        "insufficient evidence",
        "not found in the document",
        "not enough information in the indexed documents",
    )
    return not lowered or any(marker in lowered for marker in markers)
