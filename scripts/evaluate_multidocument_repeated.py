"""Seed once, then run immutable query-only multi-document repetitions."""
from __future__ import annotations

import argparse
import hashlib
import json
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
GROUNDING_LABELS = ROOT / "evaluation" / "multidocument" / "v1" / "grounding_labels.json"


def _json(path): return json.loads(path.read_text(encoding="utf-8"))
def _sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def _mean(values): return round(sum(values) / len(values), 6) if values else None


def _status(client):
    response = client.get("/system/status"); response.raise_for_status()
    return response.json()


def _points(collection):
    response = httpx.get(f"http://127.0.0.1:6342/collections/{collection}", timeout=10); response.raise_for_status()
    return response.json()["result"].get("points_count")


def seed(base_url, manifest_path):
    dataset = _json(DATASET); documents = _json(ROOT / dataset["documents"])["documents"]
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=180) as client:
        status = _status(client); logical = {}
        for logical_id, relative in documents.items():
            path = ROOT / relative
            response = client.post("/documents/ingest", files={"file": (path.name, path.read_bytes(), "text/plain")})
            response.raise_for_status(); logical[logical_id] = response.json()["document_id"]
        manifest = {"dataset_sha256": _sha(DATASET), "grounding_labels_sha256": _sha(GROUNDING_LABELS), "documents": {key: _sha(ROOT / value) for key, value in documents.items()}, "logical_document_ids": logical, "collection": status["collection"], "models": status["models"], "evaluation_features": status.get("evaluation_features", {}), "document_count": len(logical), "point_count": _points(status["collection"])}
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _verify(client, manifest):
    dataset = _json(DATASET); documents = _json(ROOT / dataset["documents"])["documents"]
    status = _status(client)
    if _sha(DATASET) != manifest["dataset_sha256"] or {key: _sha(ROOT / value) for key, value in documents.items()} != manifest["documents"]: raise RuntimeError("frozen corpus fingerprint changed")
    if "grounding_labels_sha256" in manifest and _sha(GROUNDING_LABELS) != manifest["grounding_labels_sha256"]: raise RuntimeError("grounding label fingerprint changed")
    if status["collection"] != manifest["collection"] or status["models"] != manifest["models"] or status.get("evaluation_features", {}) != manifest["evaluation_features"]: raise RuntimeError("runtime configuration changed")
    if len(manifest["logical_document_ids"]) != manifest["document_count"] or _points(status["collection"]) != manifest["point_count"]: raise RuntimeError("index consistency changed")
    return dataset


def query_only(base_url, manifest_path, output, repetitions):
    manifest = _json(manifest_path)
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=180) as client:
        dataset = _verify(client, manifest); labels = _json(GROUNDING_LABELS)["gold_grounding_eligible"]; inverse = {value: key for key, value in manifest["logical_document_ids"].items()}; runs = []
        for repetition in range(1, repetitions + 1):
            _verify(client, manifest); rows = []
            for query in dataset["queries"]:
                started = time.perf_counter(); response = client.post("/documents/query", json={"question": query["question"], "top_k": 4}); elapsed = (time.perf_counter() - started) * 1000; response.raise_for_status(); body = response.json()
                sources = [inverse.get(source["document_id"], "unknown") for source in body["sources"]]; required = set(query["required"]); cited = [int(value) for value in re.findall(r"\[(\d+)\]", body["answer"])]
                answerable = query.get("answerable", True); answer_ok = all(span.casefold() in body["answer"].casefold() for span in query["spans"]) if answerable else is_insufficient_answer(body["answer"])
                trace = body.get("evidence_trace", []); selected = [item for item in trace if item["reason"].startswith("selected")]; selected_docs = [inverse.get(item["document_id"], "unknown") for item in selected]
                precision = sum(item in required for item in selected_docs) / len(selected_docs) if required and selected_docs else None
                rows.append({"id": query["id"], "required_source_ids": sorted(required), "selected_source_ids": sources, "candidate_selection": trace, "claim_verdicts": body.get("claims", []), "gold_grounding_eligible": labels[query["id"]], "required_source_recall": len(required & set(sources)) / len(required) if required else 1.0, "selection_precision": precision, "answer_correct": answer_ok, "citation_coverage": len(set(cited) & set(range(1, len(sources) + 1))) / len(cited) if cited else 0.0, "abstention_correct": is_insufficient_answer(body["answer"]) == (not answerable), "grounded": body["grounded"], "timings_ms": body.get("timings_ms", {}), "latency_ms": round(elapsed, 3)})
            _verify(client, manifest); grounded = [row for row in rows if row["grounded"]]; false_grounded = [row for row in grounded if not row["gold_grounding_eligible"]]; runs.append({"repetition": repetition, "rows": rows, "metrics": {"required_source_recall": _mean([row["required_source_recall"] for row in rows]), "selection_precision": _mean([row["selection_precision"] for row in rows if row["selection_precision"] is not None]), "answer_correctness": _mean([row["answer_correct"] for row in rows]), "citation_coverage": _mean([row["citation_coverage"] for row in rows]), "abstention_accuracy": _mean([row["abstention_correct"] for row in rows]), "grounding_rate": _mean([row["grounded"] for row in rows]), "false_grounding_cases": len(false_grounded), "false_grounding_rate": len(false_grounded) / len(rows), "false_grounding_among_grounded": len(false_grounded) / len(grounded) if grounded else None, "latency_ms": latency_percentiles_ms([row["latency_ms"] for row in rows])}})
    output.write_text(json.dumps({"manifest": manifest, "grounding_labels_manifest_bound": "grounding_labels_sha256" in manifest, "runs": runs}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("mode", choices=("seed", "query")); parser.add_argument("--base-url", required=True); parser.add_argument("--manifest", type=Path, required=True); parser.add_argument("--output", type=Path); parser.add_argument("--repetitions", type=int, default=3); args = parser.parse_args()
    if args.mode == "seed": seed(args.base_url, args.manifest)
    else:
        if not args.output: parser.error("--output is required for query mode")
        query_only(args.base_url, args.manifest, args.output, args.repetitions)
