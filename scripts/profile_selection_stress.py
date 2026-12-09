"""Offline-only timing and Python allocation profile for context selection."""
import json
from pathlib import Path
import sys
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.rag.context_budget import select_evidence
from app.rag.retrieval import RetrievedChunk


chunks = [RetrievedChunk(i, f"doc-{i % 8}", "stress.txt", f"chunk-{i}", 1, i, f"retention policy record {i} " * 20, 1 - i / 2000) for i in range(1, 501)]
tracemalloc.start()
started = time.perf_counter()
selection = select_evidence("compare retention policy", chunks, model_context_tokens=4096, system_reserve_tokens=512, question_reserve_tokens=256, generation_reserve_tokens=512, evidence_overhead_tokens=24, diversify_documents=True, relevance_aware_diversification=True)
elapsed_ms = (time.perf_counter() - started) * 1000
_, peak_bytes = tracemalloc.get_traced_memory()
tracemalloc.stop()
print(json.dumps({"candidates": len(chunks), "selected": len(selection.chunks), "rejected": sum(item["reason"].startswith("rejected") for item in selection.decisions), "latency_ms": round(elapsed_ms, 3), "peak_python_bytes": peak_bytes, "used_tokens": selection.used_tokens}, indent=2))
