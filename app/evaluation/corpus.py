from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EvaluationQuery:
    query_id: str
    question: str
    category: str
    answerable: bool
    relevant_document_ids: tuple[str, ...]
    expected_evidence_spans: tuple[str, ...]


def load_queries(path: Path) -> list[EvaluationQuery]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    return [
        EvaluationQuery(
            query_id=row["query_id"],
            question=row["question"],
            category=row["category"],
            answerable=row["answerable"],
            relevant_document_ids=tuple(row["relevant_document_ids"]),
            expected_evidence_spans=tuple(row["expected_evidence_spans"]),
        )
        for row in rows
    ]
