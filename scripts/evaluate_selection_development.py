"""Offline comparison of development-only evidence-selection cases."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.rag.context_budget import select_evidence
from app.rag.retrieval import RetrievedChunk

DATASET = ROOT / "evaluation" / "selection" / "development" / "cases.json"


def run(relevance_aware):
    rows = []
    for case in json.loads(DATASET.read_text(encoding="utf-8"))["cases"]:
        chunks = [RetrievedChunk(index + 1, document, f"{document}.txt", chunk_id, 1, index, content, score) for index, (chunk_id, document, content, score) in enumerate(case["chunks"])]
        selection = select_evidence(case["question"], chunks, model_context_tokens=80, system_reserve_tokens=10, question_reserve_tokens=10, generation_reserve_tokens=10, evidence_overhead_tokens=1, diversify_documents=True, relevance_aware_diversification=relevance_aware)
        selected = {chunk.chunk_id for chunk in selection.chunks}; relevant = set(case["relevant"])
        rows.append({"id": case["id"], "selected": sorted(selected), "precision": len(selected & relevant) / len(selected), "recall": len(selected & relevant) / len(relevant), "estimated_context_tokens": selection.used_tokens})
    return {"precision": sum(row["precision"] for row in rows) / len(rows), "recall": sum(row["recall"] for row in rows) / len(rows), "estimated_context_tokens": sum(row["estimated_context_tokens"] for row in rows) / len(rows), "cases": rows}


if __name__ == "__main__":
    result = {"dataset": str(DATASET.relative_to(ROOT)), "current_diversification": run(False), "relevance_aware_diversification": run(True)}
    print(json.dumps(result, indent=2))
