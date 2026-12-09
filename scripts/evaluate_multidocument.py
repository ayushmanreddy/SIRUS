"""Paired opt-in evaluation of frozen multi-document labels against isolated APIs."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.evaluation.metrics import latency_percentiles_ms
from app.rag.prompts import is_insufficient_answer

DATASET = ROOT / "evaluation" / "multidocument" / "v1" / "queries.json"


def _mean(values):
    return round(sum(values) / len(values), 6) if values else None


def evaluate(base_url, label, dataset):
    docs = json.loads((ROOT / dataset["documents"]).read_text(encoding="utf-8"))["documents"]
    rows, latencies = [], []
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=180) as client:
        status = client.get("/system/status"); status.raise_for_status()
        logical = {}
        for name, relative in docs.items():
            path = ROOT / relative
            response = client.post("/documents/ingest", files={"file": (path.name, path.read_bytes(), "text/plain")})
            response.raise_for_status(); logical[response.json()["document_id"]] = name
        for query in dataset["queries"]:
            started = time.perf_counter(); response = client.post("/documents/query", json={"question": query["question"], "top_k": 4})
            elapsed = (time.perf_counter() - started) * 1000; response.raise_for_status(); body = response.json(); latencies.append(elapsed)
            sources = [logical.get(source["document_id"], "unknown") for source in body["sources"]]
            selected_trace = [item for item in body.get("evidence_trace", []) if item["reason"].startswith("selected")]
            selected_documents = list(dict.fromkeys(item["document_id"] for item in selected_trace))
            cited = [int(value) for value in re.findall(r"\[(\d+)\]", body["answer"])]
            required = set(query["required"]); answerable = query.get("answerable", True)
            span_ok = all(span.casefold() in body["answer"].casefold() for span in query["spans"])
            abstained = is_insufficient_answer(body["answer"])
            second_document = selected_documents[1] if len(selected_documents) > 1 and answerable and len(required) > 1 else None
            rows.append({"id": query["id"], "category": query["category"], "required_source_recall": len(required & set(sources)) / len(required) if required else 1.0, "answer_correct": span_ok if answerable else abstained, "citation_coverage": len(set(cited) & set(range(1, len(sources) + 1))) / len(cited) if cited else 0.0, "conflict_handled": (span_ok and len(set(cited)) >= 2) if query.get("conflict") else None, "abstention_correct": abstained == (not answerable), "grounded": body["grounded"], "selected_sources": sources, "irrelevant_selected_source_count": sum(source not in required for source in sources), "selected_source_count": len(sources), "second_document_selected": second_document, "second_document_irrelevant": second_document not in required if second_document else None, "latency_ms": round(elapsed, 3), "answer": body["answer"]})
    conflict = [row["conflict_handled"] for row in rows if row["conflict_handled"] is not None]
    selected_count = sum(row["selected_source_count"] for row in rows)
    return {"label": label, "status": "completed", "configuration": status.json(), "raw_queries": rows, "metrics": {"required_source_recall": _mean([row["required_source_recall"] for row in rows]), "answer_correctness": _mean([row["answer_correct"] for row in rows]), "citation_coverage": _mean([row["citation_coverage"] for row in rows]), "conflict_handling": _mean(conflict), "abstention_accuracy": _mean([row["abstention_correct"] for row in rows]), "grounding_rate": _mean([row["grounded"] for row in rows]), "irrelevant_selected_source_rate": sum(row["irrelevant_selected_source_count"] for row in rows) / selected_count if selected_count else None, "second_document_selection_irrelevant_rate": _mean([row["second_document_irrelevant"] for row in rows if row["second_document_irrelevant"] is not None]), "latency_ms": latency_percentiles_ms(latencies)}}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--v1-url", required=True); parser.add_argument("--v2-url", required=True); parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(); dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    result = {"benchmark": dataset["version"], "dataset": str(DATASET.relative_to(ROOT)), "label_provenance": dataset["label_provenance"]}
    if os.getenv("SIRUS_EVAL_LIVE") != "1" or os.getenv("SIRUS_EVAL_ISOLATED") != "1":
        result.update({"status": "blocked", "reason": "requires explicit live and isolated opt-in"})
    else:
        result.update({"status": "completed", "v1_dense": evaluate(args.v1_url, "v1_dense", dataset), "v2_hybrid": evaluate(args.v2_url, "v2_hybrid", dataset)})
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__": main()
