from app.rag.retrieval import RetrievedChunk
from app.rag.verification import verify_claims


def _evidence(content: str, citation_id: int = 1, document_id: str = "doc") -> RetrievedChunk:
    return RetrievedChunk(citation_id, document_id, "source.txt", f"chunk-{citation_id}", 1, 0, content, 1.0)


def test_verification_distinguishes_support_and_invalid_citations():
    claims = verify_claims("Paris is the capital of France [1]. Mars is the capital [9].", [_evidence("Paris is the capital of France.")])
    assert [claim.status for claim in claims] == ["supported", "unsupported"]
    assert claims[0].semantic_verified is False
    assert claims[1].provenance_valid is False


def test_verification_handles_missing_and_conflicting_evidence_safely():
    claims = verify_claims("Paris is not the capital of France [1].\nUncited statement.", [_evidence("Paris is the capital of France.")])
    assert [claim.status for claim in claims] == ["contradicted", "unsupported"]
    malformed = verify_claims("[broken", [_evidence("text")])
    assert malformed[0].status == "unsupported"


OBSERVED_BULLETED_RESPONSE = """Based on the retrieved evidence:
- V1 remains the stable local default [1], [2], [3].
- V2 is an experimental preview [2], [3]."""


def test_bulleted_trailing_citations_do_not_inherit_an_uncited_introduction():
    claims = verify_claims(
        OBSERVED_BULLETED_RESPONSE,
        [_evidence("V1 remains the stable local default", 1), _evidence("V1 remains the stable local default", 2), _evidence("V1 remains the stable local default", 3)],
    )
    assert [claim.citation_ids for claim in claims] == [[1, 2, 3], [2, 3]]
    assert all(claim.provenance_valid for claim in claims)
