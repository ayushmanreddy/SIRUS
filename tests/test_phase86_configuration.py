import json
from pathlib import Path


def test_phase86_configuration_uses_fresh_distinct_namespaces():
    config = json.loads(Path("configs/phase8-6-evaluation.json").read_text(encoding="utf-8"))
    entries = config["configurations"].values()
    assert len({entry["database"] for entry in entries}) == 3
    assert len({entry["collection"] for entry in entries}) == 3
    assert all(entry["collection"].startswith("evaluation_phase86_") for entry in entries)


def test_phase86_lifecycle_loads_configuration_without_automatic_variable_collisions():
    script = Path("scripts/phase7-evaluation.ps1").read_text(encoding="utf-8")
    assert '"phase86"' in script
    assert "phase8-6-evaluation.json" in script
    assert "$EvaluationProfile" in script
    assert "$profile" not in script.casefold()
    assert "Test-Phase86Api" in script
    assert "evaluation_features" in script
