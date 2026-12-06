from __future__ import annotations

import math
from statistics import median
from typing import Sequence


def _unique_ranking(retrieved: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(retrieved))


def recall_at_k(retrieved: Sequence[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 1.0
    return len(set(_unique_ranking(retrieved)[:k]) & relevant) / len(relevant)


def precision_at_k(retrieved: Sequence[str], relevant: set[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be positive")
    return sum(item in relevant for item in _unique_ranking(retrieved)[:k]) / k


def reciprocal_rank(retrieved: Sequence[str], relevant: set[str]) -> float:
    for index, item in enumerate(_unique_ranking(retrieved), start=1):
        if item in relevant:
            return 1.0 / index
    return 0.0


def ndcg_at_k(retrieved: Sequence[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 1.0
    dcg = sum(
        1.0 / math.log2(index + 1)
        for index, item in enumerate(_unique_ranking(retrieved)[:k], start=1)
        if item in relevant
    )
    ideal = sum(1.0 / math.log2(index + 1) for index in range(1, min(k, len(relevant)) + 1))
    return dcg / ideal if ideal else 0.0


def citation_validity(citation_ids: Sequence[int], available_ids: set[int]) -> float:
    if not citation_ids:
        return 1.0
    return sum(citation_id in available_ids for citation_id in citation_ids) / len(citation_ids)


def abstention_accuracy(predicted_abstentions: Sequence[bool], expected_abstentions: Sequence[bool]) -> float:
    if len(predicted_abstentions) != len(expected_abstentions):
        raise ValueError("prediction and expectation counts must match")
    if not expected_abstentions:
        return 1.0
    return sum(predicted == expected for predicted, expected in zip(predicted_abstentions, expected_abstentions, strict=True)) / len(expected_abstentions)


def latency_percentiles_ms(latencies_ms: Sequence[float]) -> dict[str, float | None]:
    if not latencies_ms:
        return {"p50": None, "p95": None}
    ordered = sorted(latencies_ms)

    def percentile(percent: float) -> float:
        index = max(0, math.ceil(percent * len(ordered)) - 1)
        return round(float(ordered[index]), 3)

    return {"p50": percentile(0.50), "p95": percentile(0.95)}
