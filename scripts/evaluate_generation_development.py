"""Fixed-evidence baseline/revised prompt comparison using the existing model."""
import argparse
import asyncio
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.llm_client import OllamaClient
from app.rag.prompts import build_rag_prompt
from app.rag.retrieval import RetrievedChunk
from app.rag.verification import verify_claims, verify_semantically


async def main(args):
    cases = json.loads((ROOT / "evaluation/generation/development/cases.json").read_text(encoding="utf-8"))["cases"]
    client = OllamaClient(args.url, timeout=60); output = {"model": args.model, "cases": []}
    try:
        if (await client.health(args.model))["status"] != "healthy": raise RuntimeError("model unavailable")
        for case in cases:
            evidence = [RetrievedChunk(1, case["id"], "development.txt", case["id"] + "-chunk", 1, 0, case["evidence"], 1.0)]
            row = {"id": case["id"], "focus": case["focus"], "modes": {}}
            for name, atomic in (("baseline", False), ("revised", True)):
                system, prompt = build_rag_prompt(case["question"], evidence, organize=True, atomic_guidance=atomic)
                answer = (await client.generate(args.model, prompt, system=system, temperature=0.0)).strip()
                claims = await verify_semantically(answer, evidence, verify_claims(answer, evidence), client, args.model)
                row["modes"][name] = {"answer": answer, "claim_count": len(claims), "grounded": bool(claims) and all(c.semantic_verified for c in claims), "rejections": [c.verification_rejection for c in claims if c.verification_rejection]}
            output["cases"].append(row)
    finally: await client.close()
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--url", default="http://127.0.0.1:11434"); parser.add_argument("--model", default="llama3.2:3b"); asyncio.run(main(parser.parse_args()))
