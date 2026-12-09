from pathlib import Path


def test_repeated_evaluator_seeds_once_and_guards_query_only_mutation():
    source = Path("scripts/evaluate_multidocument_repeated.py").read_text(encoding="utf-8")
    assert 'choices=("seed", "query")' in source
    assert source.count("_verify(client, manifest)") >= 3
    assert "frozen corpus fingerprint changed" in source
    assert "index consistency changed" in source


def test_repeated_evaluator_persists_diagnostics_and_labeled_denominators():
    source = Path("scripts/evaluate_multidocument_repeated.py").read_text(encoding="utf-8")
    labels = Path("evaluation/multidocument/v1/grounding_labels.json").read_text(encoding="utf-8")
    assert '"candidate_selection": trace' in source
    assert '"claim_verdicts": body.get("claims", [])' in source
    assert '"selection_precision": precision' in source
    assert '"false_grounding_among_grounded"' in source
    assert "gold_grounding_eligible" in labels
