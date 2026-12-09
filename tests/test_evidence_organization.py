from app.rag.evidence_organization import organize_evidence
from app.rag.prompts import build_rag_prompt
from app.rag.retrieval import RetrievedChunk


def chunk(citation_id, document, content, section=()):
    return RetrievedChunk(citation_id, document, f"{document}.txt", f"{document}-{citation_id}", 1, citation_id, content, 1.0, section)


def test_cross_document_evidence_is_grouped_by_document_section_and_provenance():
    first = chunk(4, "alpha", "Alpha policy", ("Policies", "Access"))
    second = chunk(2, "beta", "Beta policy", ("Policies",))
    organization = organize_evidence([second, first])
    assert [item.citation_id for item in organization.chunks] == [4, 2]
    _, prompt = build_rag_prompt("Compare policies", [second, first], organize=True)
    assert "section: Policies > Access" in prompt
    assert "[4] source: alpha.txt" in prompt
    assert "[2] source: beta.txt" in prompt


def test_duplicate_and_conflicting_evidence_are_deterministically_marked():
    duplicate = chunk(2, "beta", "Retention is 30 days.")
    original = chunk(1, "alpha", "Retention is 30 days.")
    conflict = chunk(3, "gamma", "Retention is 90 days.")
    organization = organize_evidence([duplicate, conflict, original])
    assert organization.duplicates == {2: 1}
    assert organization.conflicts == {1: (3,), 3: (1,)}
    _, prompt = build_rag_prompt("Compare retention", [duplicate, conflict, original], organize=True)
    assert "duplicate of [1]" in prompt
    assert "potential conflict with [3]" in prompt


def test_missing_information_stays_explicitly_empty():
    _, prompt = build_rag_prompt("What is unknown?", [])
    assert "(no evidence retrieved)" in prompt
