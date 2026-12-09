"""Run the versioned SIRUS dense-retrieval evaluation against an isolated live stack.

Set SIRUS_EVAL_LIVE=1 and SIRUS_EVAL_ISOLATED=1 only when the endpoint uses
separate SQLite and Qdrant storage. Normal invocation records a blocked result.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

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

CORPUS = ROOT / "evaluation" / "corpus" / "v1"


def _revision() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else "unavailable"


def _base_result(benchmark: str = "dense-v1") -> dict[str, object]:
    return {
        "benchmark": benchmark,
        "corpus_version": "v1",
        "git_revision": _revision(),
        "configuration": {"retrieval": "dense_cosine_qdrant", "top_k": 4},
        "models": {"embedding": "unavailable", "answer": "unavailable"},
    }


def _write(output: Path, result: dict[str, object]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _blocked_result(reason: str) -> dict[str, object]:
    return {**_base_result(), "status": "blocked", "reason": reason, "metrics": None}


def run_live(base_url: str, benchmark: str) -> dict[str, object]:
    documents = json.loads((CORPUS / "documents.json").read_text(encoding="utf-8"))["documents"]
    queries = load_queries(CORPUS / "queries.json")
    logical_ids: dict[str, str] = {}
    latencies: list[float] = []
    retrieval_scores: list[dict[str, float]] = []
    citation_scores: list[float] = []
    expected_abstentions: list[bool] = []
    predicted_abstentions: list[bool] = []
    answer_scores: list[float] = []
    context_tokens: list[int] = []
    evidence_counts: list[int] = []
    raw_queries: list[dict[str, object]] = []
    indexed_documents: list[dict[str, object]] = []

    with httpx.Client(base_url=base_url.rstrip("/"), timeout=180.0) as client:
        ready = client.get("/health/ready")
        ready.raise_for_status()
        status = client.get("/system/status")
        status.raise_for_status()
        service = status.json()
        preflight = client.get("/system/preflight")
        preflight.raise_for_status()
        indexing_started_at = time.perf_counter()
        for logical_id, relative_path in documents.items():
            path = ROOT / relative_path
            response = client.post(
                "/documents/ingest",
                files={"file": (path.name, path.read_bytes(), "text/plain")},
            )
            response.raise_for_status()
            ingested = response.json()
            logical_ids[ingested["document_id"]] = logical_id
            indexed_documents.append({"logical_document_id": logical_id, "chunk_count": ingested["chunk_count"]})
        indexing_elapsed_ms = round((time.perf_counter() - indexing_started_at) * 1000, 3)

        for query in queries:
            started_at = time.perf_counter()
            response = client.post("/documents/query", json={"question": query.question, "top_k": 4})
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            response.raise_for_status()
            body = response.json()
            latencies.append(elapsed_ms)
            retrieved = [logical_ids.get(source["document_id"], "unknown") for source in body["sources"]]
            relevant = set(query.relevant_document_ids)
            retrieval_scores.append(
                {
                    "recall": recall_at_k(retrieved, relevant, 4),
                    "precision": precision_at_k(retrieved, relevant, 4),
                    "mrr": reciprocal_rank(retrieved, relevant),
                    "ndcg": ndcg_at_k(retrieved, relevant, 4),
                }
            )
            cited = [int(value) for value in re.findall(r"\[(\d+)\]", body["answer"])]
            citation_scores.append(citation_validity(cited, set(range(1, len(body["sources"]) + 1))))
            expected_abstentions.append(not query.answerable)
            predicted_abstentions.append(not body["evidence_retrieved"])
            answer_scores.append(
                float(
                    not query.answerable
                    and not body["evidence_retrieved"]
                    or query.answerable
                    and all(span.lower() in body["answer"].lower() for span in query.expected_evidence_spans)
                )
            )
            context_tokens.append(int(body.get("context_tokens_estimated", 0)))
            evidence_counts.append(len(body["sources"]))
            raw_queries.append(
                {
                    "query_id": query.query_id,
                    "category": query.category,
                    "answerable": query.answerable,
                    "retrieved_document_ids": retrieved,
                    "citation_ids": cited,
                    "evidence_retrieved": body["evidence_retrieved"],
                    "latency_ms": round(elapsed_ms, 3),
                    "context_tokens_estimated": context_tokens[-1],
                    "evidence_count": evidence_counts[-1],
                    "answer_correct": bool(answer_scores[-1]),
                }
            )

    averages = {
        name: round(sum(row[name] for row in retrieval_scores) / len(retrieval_scores), 6)
        for name in ("recall", "precision", "mrr", "ndcg")
    }
    return {
        **_base_result(benchmark),
        "status": "completed",
        "models": service["models"],
        "configuration": {**_base_result(benchmark)["configuration"], "collection": service["collection"], "structured_processing_enabled": os.getenv("STRUCTURED_PROCESSING_ENABLED", "false")},
        "hardware": preflight.json()["hardware"],
        "query_count": len(queries),
        "indexing": {"chunk_count": sum(item["chunk_count"] for item in indexed_documents), "latency_ms": indexing_elapsed_ms, "documents": indexed_documents},
        "raw_queries": raw_queries,
        "metrics": {
            "recall_at_4": averages["recall"],
            "precision_at_4": averages["precision"],
            "mrr": averages["mrr"],
            "ndcg_at_4": averages["ndcg"],
            "citation_validity": round(sum(citation_scores) / len(citation_scores), 6),
            "abstention_accuracy": abstention_accuracy(predicted_abstentions, expected_abstentions),
            "answer_correctness": round(sum(answer_scores) / len(answer_scores), 6),
            "estimated_context_tokens": round(sum(context_tokens) / len(context_tokens), 3),
            "evidence_retention": round(sum(evidence_counts) / (len(evidence_counts) * 4), 6),
            "latency_ms": latency_percentiles_ms(latencies),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "v2" / "evaluations" / "dense-v1-live.json")
    parser.add_argument("--benchmark", default="dense-v1")
    args = parser.parse_args()
    enabled = os.getenv("SIRUS_EVAL_LIVE", "").lower() in {"1", "true", "yes"}
    isolated = os.getenv("SIRUS_EVAL_ISOLATED", "").lower() in {"1", "true", "yes"}
    if not enabled or not isolated:
        result = _blocked_result("live benchmark requires SIRUS_EVAL_LIVE=1 and SIRUS_EVAL_ISOLATED=1")
        _write(args.output, result)
        return 2
    try:
        result = run_live(args.base_url, args.benchmark)
    except httpx.HTTPStatusError as error:
        detail = ""
        try:
            detail = str(error.response.json().get("detail", ""))
        except ValueError:
            detail = error.response.text[:200]
        result = _blocked_result(
            f"live benchmark request failed: HTTP {error.response.status_code} "
            f"{error.request.method} {error.request.url.path}: {detail or 'no response detail'}"
        )
        _write(args.output, result)
        return 2
    except httpx.HTTPError as error:
        result = _blocked_result(f"live benchmark endpoint unavailable: {type(error).__name__}")
        _write(args.output, result)
        return 2
    _write(args.output, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
