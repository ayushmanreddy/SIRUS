from __future__ import annotations

import math
from pathlib import Path

import pytest

from app.evaluation.corpus import load_queries
from app.evaluation.metrics import (
    abstention_accuracy,
    citation_validity,
    latency_percentiles_ms,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


def test_rank_metrics_with_multiple_relevant_documents():
    retrieved = ["wrong", "b", "a", "other"]
    relevant = {"a", "b"}
    assert recall_at_k(retrieved, relevant, 2) == 0.5
    assert precision_at_k(retrieved, relevant, 2) == 0.5
    assert reciprocal_rank(retrieved, relevant) == 0.5
    assert ndcg_at_k(retrieved, relevant, 2) == pytest.approx(
        (1 / math.log2(3)) / (1 + 1 / math.log2(3))
    )


def test_metric_edge_cases():
    assert recall_at_k([], set(), 4) == 1.0
    assert ndcg_at_k([], set(), 4) == 1.0
    assert citation_validity([1, 3, 9], {1, 3}) == pytest.approx(2 / 3)
    assert citation_validity([], set()) == 1.0
    assert abstention_accuracy([True, False], [True, True]) == 0.5
    assert latency_percentiles_ms([1, 2, 3, 4, 5]) == {"p50": 3.0, "p95": 5.0}


def test_document_rank_metrics_do_not_count_duplicate_chunks_twice():
    retrieved = ["a", "a", "b"]
    relevant = {"a", "b"}
    assert recall_at_k(retrieved, relevant, 3) == 1.0
    assert precision_at_k(retrieved, relevant, 3) == pytest.approx(2 / 3)
    assert ndcg_at_k(retrieved, relevant, 3) == 1.0


def test_precision_rejects_invalid_k_and_abstention_requires_equal_lengths():
    with pytest.raises(ValueError):
        precision_at_k([], set(), 0)
    with pytest.raises(ValueError):
        abstention_accuracy([True], [])


def test_versioned_corpus_has_forty_labeled_queries():
    root = Path(__file__).resolve().parents[1]
    queries = load_queries(root / "evaluation" / "corpus" / "v1" / "queries.json")
    assert len(queries) == 40
    assert {query.category for query in queries} >= {
        "semantic", "exact_identifier", "numerical", "multi_document", "conflicting_evidence", "unanswerable"
    }
    assert all(query.relevant_document_ids for query in queries if query.answerable)
    assert all(not query.relevant_document_ids for query in queries if not query.answerable)
