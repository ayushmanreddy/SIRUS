import json
from unittest.mock import AsyncMock

import pytest

from app.rag.context_budget import select_evidence
from app.rag.evidence_organization import organize_evidence
from app.rag.retrieval import RetrievedChunk
from app.rag.verification import verify_claims, verify_semantically


def chunk(citation, document, content, score=1.0):
    return RetrievedChunk(citation, document, f"{document}.txt", f"{document}-{citation}", 1, citation, content, score)


def select(question, chunks):
    return select_evidence(question, chunks, model_context_tokens=256, system_reserve_tokens=32, question_reserve_tokens=32, generation_reserve_tokens=32, evidence_overhead_tokens=4, diversify_documents=True, relevance_aware_diversification=True)


def test_oversized_evidence_fails_gracefully_with_a_budget_reason():
    result = select("retention", [chunk(1, "a", "retention " * 2000)])
    assert result.chunks == []
    assert result.decisions[0]["reason"] == "rejected_budget"


def test_overflow_preserves_provenance_and_rejects_excess_candidates():
    result = select("retention", [chunk(index, "a", f"retention record {index} " * 20, 1 - index / 100) for index in range(1, 20)])
    assert result.used_tokens <= result.available_tokens
    assert all(item.document_id and item.chunk_id for item in result.chunks)
    assert any(item["reason"].startswith("rejected") for item in result.decisions)


def test_duplicate_and_conflicting_sources_remain_distinct_and_traceable():
    evidence = [chunk(1, "a", "retention is 30 days"), chunk(2, "b", "retention is 30 days"), chunk(3, "c", "retention is 90 days")]
    organization = organize_evidence(evidence)
    assert organization.duplicates == {2: 1}
    assert organization.conflicts == {1: (3,), 3: (1,)}


def test_lexical_paraphrase_does_not_crash_or_forge_selection_provenance():
    result = select("two weeks", [chunk(1, "a", "The archive lends maps for fourteen days.")])
    assert [item.citation_id for item in result.chunks] == [1]
    assert result.decisions == [{"citation_id": 1, "document_id": "a", "chunk_id": "a-1", "score": 1.0, "reason": "selected"}]


@pytest.mark.asyncio
@pytest.mark.parametrize("response,reason", [("{broken", "invalid_verdict"), (TimeoutError(), "timeout")])
async def test_malformed_or_timed_out_verifier_fails_closed_with_category(response, reason):
    evidence = [chunk(1, "a", "Paris is the capital of France.")]
    claims = verify_claims("Paris is the capital of France [1].", evidence)
    llm = AsyncMock()
    llm.generate.side_effect = response if isinstance(response, Exception) else None
    if not isinstance(response, Exception):
        llm.generate.return_value = response
    verified = await verify_semantically("Paris is the capital of France [1].", evidence, claims, llm, "existing-model")
    assert not verified[0].semantic_verified
    assert verified[0].verification_rejection == reason
