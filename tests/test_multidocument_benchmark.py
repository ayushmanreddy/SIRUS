import json
from pathlib import Path


def test_multidocument_benchmark_is_separately_frozen_and_balanced():
    path = Path("evaluation/multidocument/v1/queries.json")
    dataset = json.loads(path.read_text(encoding="utf-8"))
    queries = dataset["queries"]
    assert dataset["version"] == "multidocument-v1"
    assert len(queries) == 20
    assert {"comparison", "synthesis", "conflict", "missing", "distractor", "partial"} <= {query["category"] for query in queries}
    assert sum(bool(query.get("conflict")) for query in queries) >= 3
    assert sum(not query.get("answerable", True) for query in queries) >= 2


def test_multidocument_evaluator_separates_source_and_second_document_metrics():
    evaluator = Path("scripts/evaluate_multidocument.py").read_text(encoding="utf-8")
    assert "irrelevant_selected_source_rate" in evaluator
    assert "second_document_selection_irrelevant_rate" in evaluator


def test_generation_development_cases_are_separate_and_cover_verification_failures():
    cases = json.loads(Path("evaluation/generation/development/cases.json").read_text(encoding="utf-8"))["cases"]
    assert len(cases) == 6
    assert {"atomic_citations", "duration_paraphrase", "semantic_paraphrase", "compound_partial", "comparison_citations", "missing_information"} == {case["focus"] for case in cases}
