from scripts.evaluate_verification import summarize
from scripts.diagnose_verification import diagnose


def row(labels, predictions, grounded=False, gold_grounding_eligible=False):
    return {"atomic_claims": [{"label": label, "predicted_supported": predicted}
                             for label, predicted in zip(labels, predictions)],
            "grounded": grounded, "gold_grounding_eligible": gold_grounding_eligible,
            "answer_abstained": False, "answer_correct": False,
            "timeout": False, "latency_ms": 100}


def test_metrics_separate_false_grounding_from_claim_recall():
    result = summarize([
        row(["supported", "unsupported"], [True, True], grounded=True),
        row(["supported"], [False]),
    ])
    assert result["claim_precision"] == 0.5
    assert result["claim_recall"] == 0.5
    assert result["claim_f1"] == 0.5
    assert result["false_grounding_rate"] == 0.5
    assert result["false_grounding_among_grounded"] == 1.0
    assert result["answer_abstention_rate"] == 0.0


def test_disabled_precision_is_undefined_not_perfect():
    result = summarize([row(["supported", "contradicted"], [False, False])])
    assert result["claim_precision"] is None
    assert result["claim_recall"] == 0
    assert result["false_grounding_rate"] == 0
    assert result["false_grounding_among_grounded"] is None


def test_grounding_eligibility_requires_valid_provenance_beyond_semantic_support():
    result = summarize([row(["supported"], [True], grounded=True)])
    assert result["false_grounding_rate"] == 1.0


def test_diagnosis_separates_negative_coverage_from_schema_and_quote_errors():
    source = {"id": "test", "claims": [{"text": "Known fact"}],
              "atomic_claims": [{"text": "Known fact", "label": "supported",
                                 "predicted_supported": False, "extracted_unit_matches": 1}],
              "evidence": "Known fact", "llm_calls": [{"timeout": False, "response":
                  '{"coverage_complete":false,"claims":[{"claim_id":1,"status":"supported",'
                  '"spans":[{"citation_id":1,"quote":"Known fact"}]}]}'}]}
    result = diagnose({"modes": {"enabled": [source]}})
    assert result["missed_supported_atoms"] == 1
    assert set(result["categories"]) == {"coverage_declared_incomplete"}


def test_diagnosis_detects_duplicate_keys_and_fabricated_quote():
    source = {"id": "test", "claims": [{"text": "Known fact"}],
              "atomic_claims": [{"text": "Known fact", "label": "supported",
                                 "predicted_supported": False, "extracted_unit_matches": 1}],
              "evidence": "Known fact", "llm_calls": [{"timeout": False, "response":
                  '{"coverage_complete":false,"coverage_complete":true,"claims":[{"claim_id":1,'
                  '"status":"supported","spans":[{"citation_id":1,"quote":"Fabrication"}]}]}'}]}
    categories = diagnose({"modes": {"enabled": [source]}})["categories"]
    assert categories["schema_noncompliance"]["count"] == 1
    assert categories["quote_mismatch"]["count"] == 1
