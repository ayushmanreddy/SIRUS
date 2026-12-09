"""Paired, fixed-answer verification evaluation; no retrieval or generation tuning."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.llm_client import OllamaClient
from app.rag.prompts import is_insufficient_answer
from app.rag.retrieval import RetrievedChunk
from app.rag.verification import verify_claims, verify_semantically
from app.evaluation.metrics import latency_percentiles_ms


class RecordedLLM:
    def __init__(self, client):
        self.client = client
        self.calls = []

    async def generate(self, *args, **kwargs):
        call = {"model": args[0], "prompt": args[1], "system": kwargs.get("system"),
                "response_schema": kwargs.get("response_schema"),
                "response": None, "error": None, "timeout": False}
        self.calls.append(call)
        start = time.perf_counter()
        try:
            call["response"] = await self.client.generate(*args, **kwargs)
            return call["response"]
        except asyncio.CancelledError:
            call["timeout"] = True
            call["error"] = "verification_deadline"
            raise
        except Exception as error:
            call["error"] = type(error).__name__
            raise
        finally:
            call["latency_ms"] = (time.perf_counter() - start) * 1000


def normalized(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def summarize(rows):
    tp = fp = fn = 0
    for row in rows:
        for claim in row["atomic_claims"]:
            positive, predicted = claim["label"] == "supported", claim["predicted_supported"]
            tp += positive and predicted
            fp += not positive and predicted
            fn += positive and not predicted
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    return {
        "claim_precision": precision, "claim_recall": recall,
        "claim_f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        "tp": tp, "fp": fp, "fn": fn,
        "false_grounding_rate": sum(r["grounded"] and not r["gold_grounding_eligible"] for r in rows) / len(rows),
        "false_grounding_among_grounded": (
            sum(r["grounded"] and not r["gold_grounding_eligible"] for r in rows) / sum(r["grounded"] for r in rows)
            if any(r["grounded"] for r in rows) else None),
        "grounding_rate": sum(r["grounded"] for r in rows) / len(rows),
        "answer_abstention_rate": sum(r["answer_abstained"] for r in rows) / len(rows),
        "answer_correctness": sum(r["answer_correct"] for r in rows) / len(rows),
        "timeout_rate": sum(r["timeout"] for r in rows) / len(rows),
        "latency_ms": latency_percentiles_ms([r["latency_ms"] for r in rows]),
    }


async def evaluate(args):
    dataset_bytes = args.dataset.read_bytes()
    dataset = json.loads(dataset_bytes)
    client = OllamaClient("http://127.0.0.1:11434", timeout=60)
    health = await client.health(args.model)
    if health["status"] != "healthy":
        raise RuntimeError(health)
    output = {"dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
              "dataset_version": dataset["version"], "label_provenance": dataset["label_provenance"],
              "model": args.model, "design": "paired fixed answers, live semantic verification only",
              "modes": {"disabled": [], "enabled": []}}
    try:
        for index, case in enumerate(dataset["cases"]):
            evidence = [RetrievedChunk(1, case["id"], "challenge.txt", case["id"] + "-chunk", 1, 0, case["evidence"], 1.0)]
            # Alternate order; labels are used only for scoring after inference.
            for mode in (["disabled", "enabled"] if index % 2 == 0 else ["enabled", "disabled"]):
                recorder = RecordedLLM(client)
                start = time.perf_counter()
                claims = verify_claims(case["answer"], evidence)
                if mode == "enabled":
                    claims = await verify_semantically(case["answer"], evidence, claims, recorder, args.model)
                elapsed = (time.perf_counter() - start) * 1000
                # Disabled mirrors V1: lexical diagnostics never grant grounding.
                grounded = bool(claims) and all(c.semantic_verified for c in claims)
                atomics = []
                for gold in case["claims"]:
                    matches = [c for c in claims if normalized(gold["text"]) in normalized(c.text)]
                    atomics.append({**gold, "predicted_supported": bool(matches) and all(c.semantic_verified for c in matches),
                                    "extracted_unit_matches": len(matches)})
                semantically_supported = all(c["label"] == "supported" for c in case["claims"])
                grounding_eligible = semantically_supported and bool(claims) and all(
                    claim.provenance_valid for claim in claims
                )
                row = {"id": case["id"], "category": case["category"], "answer": case["answer"],
                       "evidence": case["evidence"], "rationale": case["rationale"], "claims": [asdict(c) for c in claims],
                       "atomic_claims": atomics, "grounded": grounded,
                        "gold_semantically_supported": semantically_supported,
                        "gold_grounding_eligible": grounding_eligible,
                        "answer_correct": semantically_supported, "answer_abstained": is_insufficient_answer(case["answer"]),
                       "timeout": any(c["timeout"] for c in recorder.calls), "latency_ms": elapsed,
                       "llm_calls": recorder.calls}
                output["modes"][mode].append(row)
            print(case["id"], "completed", flush=True)
        output["metrics"] = {mode: summarize(rows) for mode, rows in output["modes"].items()}
        args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(output["metrics"], indent=2))
    finally:
        await client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=ROOT / "evaluation/verification/v1/claims.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="llama3.2:3b")
    asyncio.run(evaluate(parser.parse_args()))
