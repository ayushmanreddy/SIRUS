"""Read recorded inference only; overlapping failure flags are not causal attribution."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from scripts.evaluate_verification import normalized


def diagnose(data):
    flags = defaultdict(list)
    missed_supported = 0
    for row in data["modes"]["enabled"]:
        case_flags = set()
        atoms, units = row["atomic_claims"], row["claims"]
        missed_supported += sum(a["label"] == "supported" and not a["predicted_supported"] for a in atoms)
        if any(a["extracted_unit_matches"] == 0 for a in atoms):
            case_flags.add("extraction_missing_atom")
        if any(sum(normalized(a["text"]) in normalized(u["text"]) for a in atoms) > 1 for u in units):
            case_flags.add("extraction_compound_unit")
        if not row["llm_calls"]:
            case_flags.add("citation_precheck_rejection")
        for call in row["llm_calls"]:
            if call["timeout"]:
                case_flags.add("timeout")
            duplicates = []

            def pairs(items):
                value = {}
                for key, item in items:
                    if key in value:
                        duplicates.append(key)
                    value[key] = item
                return value

            try:
                result = json.loads(call["response"], object_pairs_hook=pairs)
                if duplicates:
                    case_flags.add("schema_noncompliance")
                if not isinstance(result, dict) or set(result) != {"coverage_complete", "claims"}:
                    raise ValueError()
                if result["coverage_complete"] is not True:
                    case_flags.add("coverage_declared_incomplete")
                verdicts = result["claims"]
                if not isinstance(verdicts, list):
                    raise ValueError()
                if [v.get("claim_id") for v in verdicts] != list(range(1, len(units) + 1)):
                    case_flags.add("coverage_missing_or_wrong_units")
                for verdict in verdicts:
                    if set(verdict) != {"claim_id", "status", "spans"}:
                        case_flags.add("schema_noncompliance")
                    for span in verdict.get("spans", []):
                        if not isinstance(span.get("quote"), str) or not span["quote"].strip() or span["quote"] not in row["evidence"]:
                            case_flags.add("quote_mismatch")
                    cid = verdict.get("claim_id")
                    if type(cid) is int and 1 <= cid <= len(units):
                        gold = [a for a in atoms if normalized(a["text"]) in normalized(units[cid-1]["text"])]
                        if gold and all(a["label"] == "supported" for a in gold) and verdict.get("status") != "supported":
                            case_flags.add("semantic_false_negative_verdict")
                        if any(a["label"] != "supported" for a in gold) and verdict.get("status") == "supported":
                            case_flags.add("semantic_false_positive_verdict")
            except (ValueError, TypeError, KeyError, AttributeError):
                case_flags.add("schema_noncompliance")
        for flag in case_flags:
            flags[flag].append(row["id"])
    return {"cases": len(data["modes"]["enabled"]), "missed_supported_atoms": missed_supported,
            "categories_overlap": True,
            "categories": {key: {"count": len(ids), "case_ids": ids} for key, ids in sorted(flags.items())}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = diagnose(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
