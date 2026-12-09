from app.rag.context_budget import select_evidence
from app.rag.prompts import build_rag_prompt, format_evidence_block
from app.rag.retrieval import RetrievedChunk
from app.config import Settings


def _chunk(citation_id: int, content: str, *, score: float = 1.0, document_id: str = "doc") -> RetrievedChunk:
    return RetrievedChunk(citation_id, document_id, "doc.txt", f"chunk-{citation_id}", 1, citation_id, content, score)


def test_selection_keeps_highest_ranked_evidence_within_budget():
    result = select_evidence("question", [_chunk(1, "a" * 120, score=0.9), _chunk(2, "b" * 120, score=0.8)], model_context_tokens=130, system_reserve_tokens=20, question_reserve_tokens=10, generation_reserve_tokens=20, evidence_overhead_tokens=5)
    assert [chunk.citation_id for chunk in result.chunks] == [1]
    assert result.used_tokens <= result.available_tokens
    assert result.token_count_exact is False
    assert result.used_tokens > 30  # Includes citation/provenance formatting.
    _, prompt = build_rag_prompt("question", result.chunks)
    assert "[1]" in prompt
    assert "[2]" not in prompt


def test_selection_removes_overlapping_chunks_and_preserves_citation_ids():
    result = select_evidence("question", [_chunk(3, "alpha beta gamma delta", score=0.9), _chunk(8, "alpha beta gamma", score=0.8), _chunk(9, "separate evidence", score=0.7)], model_context_tokens=200, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1)
    assert [chunk.citation_id for chunk in result.chunks] == [3, 9]


def test_selection_rejects_oversized_or_zero_budget_evidence():
    result = select_evidence("question", [_chunk(1, "x" * 400)], model_context_tokens=100, system_reserve_tokens=40, question_reserve_tokens=30, generation_reserve_tokens=30, evidence_overhead_tokens=1)
    assert result.available_tokens == 0
    assert result.chunks == []
    assert result.decisions[0]["reason"] == "rejected_budget"
    assert "content" not in result.decisions[0]


def test_structured_processing_defaults_to_hybrid_while_v1_stays_dense():
    assert Settings(structured_processing_enabled=False).effective_retrieval_mode == "dense"
    assert Settings(structured_processing_enabled=True).effective_retrieval_mode == "hybrid"
    assert Settings(structured_processing_enabled=True, retrieval_mode="dense").effective_retrieval_mode == "dense"


def test_selection_handles_empty_and_conflicting_evidence_without_deduping_documents():
    empty = select_evidence("question", [], model_context_tokens=200, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1)
    conflicting = select_evidence("question", [_chunk(1, "retention is 30 days", document_id="a"), _chunk(2, "retention is 90 days", document_id="b")], model_context_tokens=300, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1)
    assert empty.chunks == []
    assert [chunk.citation_id for chunk in conflicting.chunks] == [1, 2]
    assert "[1]" in format_evidence_block(conflicting.chunks[0])


def test_selection_accounts_for_cross_document_relationship_framing():
    result = select_evidence("question", [_chunk(1, "retention is 30 days", document_id="a"), _chunk(2, "retention is 90 days", document_id="b")], model_context_tokens=300, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1, organize=True)
    assert result.used_tokens <= result.available_tokens


def test_v2_selection_prefers_a_second_document_before_more_same_document_evidence():
    chunks = [_chunk(1, "first document", score=0.9, document_id="a"), _chunk(2, "second same document", score=0.8, document_id="a"), _chunk(3, "second document", score=0.7, document_id="b")]
    result = select_evidence("compare", chunks, model_context_tokens=300, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1, organize=True, diversify_documents=True)
    assert [chunk.citation_id for chunk in result.chunks][:2] == [1, 3]


def test_relevance_aware_diversification_does_not_force_a_distractor_document():
    chunks = [_chunk(1, "retention policy details", score=0.9, document_id="a"), _chunk(2, "retention exception details", score=0.8, document_id="a"), _chunk(3, "unrelated sales forecast", score=0.7, document_id="b")]
    current = select_evidence("retention policy", chunks, model_context_tokens=80, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1, diversify_documents=True)
    aware = select_evidence("retention policy", chunks, model_context_tokens=80, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1, diversify_documents=True, relevance_aware_diversification=True)
    assert [chunk.citation_id for chunk in current.chunks] == [1, 3]
    assert [chunk.citation_id for chunk in aware.chunks] == [1, 2]
    assert any(item["reason"] == "rejected_irrelevant" for item in aware.decisions)


def test_relevance_aware_diversification_keeps_relevant_conflicting_documents():
    chunks = [_chunk(1, "retention is 30 days", score=0.9, document_id="a"), _chunk(2, "retention exception", score=0.8, document_id="a"), _chunk(3, "retention is 90 days", score=0.7, document_id="b")]
    result = select_evidence("compare retention", chunks, model_context_tokens=80, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1, diversify_documents=True, relevance_aware_diversification=True)
    assert [chunk.citation_id for chunk in result.chunks] == [1, 3]
