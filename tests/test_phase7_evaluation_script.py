from pathlib import Path
import json
import os
import subprocess
import sys

import pytest


def test_phase7_state_is_atomic_and_persists_each_launch():
    script = Path("scripts/phase7-evaluation.ps1").read_text(encoding="utf-8")
    assert "function Save-State" in script
    assert "Move-Item -LiteralPath $temporary -Destination $statePath -Force" in script
    assert script.count("Save-State $records") == 6


def test_phase7_stop_retains_state_for_partial_or_missing_ownership():
    script = Path("scripts/phase7-evaluation.ps1").read_text(encoding="utf-8")
    assert 'throw "No tracked Phase 7 process state exists."' in script
    assert "$remaining += $record" in script
    assert "Save-State $remaining; throw" in script
    assert "Remove-Item -LiteralPath $statePath" in script
    assert "foreach ($decodedRecord in $decoded)" in script
    assert "$record.pid -is [array]" in script


def test_phase8_baseline_lifecycle_is_isolated_and_feature_matched():
    script = Path("scripts/phase7-evaluation.ps1").read_text(encoding="utf-8")
    assert "phase8-v2-baseline.db" in script
    assert "evaluation_phase8_v2_baseline" in script
    assert "--port 8002" in script
    assert "RELEVANCE_AWARE_DIVERSIFICATION=false" in script
    assert "ATOMIC_CLAIM_GUIDANCE=false" in script
    assert "RELEVANCE_AWARE_DIVERSIFICATION=true" in script
    assert "ATOMIC_CLAIM_GUIDANCE=true" in script


def test_evaluation_profiles_are_mutually_exclusive_on_shared_qdrant_port():
    script = Path("scripts/phase7-evaluation.ps1").read_text(encoding="utf-8")
    assert "$otherStatePath" in script
    assert "Another evaluation profile is tracked" in script


POWERSHELL = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
requires_windows_powershell_51 = pytest.mark.skipif(
    sys.platform != "win32",
    reason="requires Windows PowerShell 5.1 lifecycle runtime",
)


def _spawn_disposable(count):
    command = "$records=@();1..%s|ForEach-Object{$p=Start-Process -PassThru cmd.exe -ArgumentList '/c','ping -n 60 127.0.0.1 > nul';$records+=@{pid=$p.Id;start_time=$p.StartTime.ToUniversalTime().ToString('o')}};$records|ConvertTo-Json -Compress" % count
    output = subprocess.run([POWERSHELL, "-NoProfile", "-Command", command], check=True, text=True, capture_output=True).stdout
    return json.loads(output)


def _stop_with_state(state):
    return subprocess.run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "scripts/phase7-evaluation.ps1", "stop"],
        cwd=Path.cwd(), env={**os.environ, "SIRUS_PHASE7_STATE_PATH": str(state)}, text=True, capture_output=True,
    )


def _cleanup(pids):
    for process_id in pids:
        subprocess.run(["taskkill.exe", "/PID", str(process_id), "/T", "/F"], capture_output=True)


@requires_windows_powershell_51
def test_stop_uses_powershell_51_for_zero_records(tmp_path):
    state = tmp_path / "state.json"; state.write_text("[]", encoding="ascii")
    completed = _stop_with_state(state)
    assert completed.returncode == 0, completed.stderr
    assert not state.exists()


@pytest.mark.parametrize("count", [1, 2])
@requires_windows_powershell_51
def test_stop_uses_powershell_51_for_one_and_multiple_owned_records(tmp_path, count):
    records = _spawn_disposable(count)
    if isinstance(records, dict):
        records = [records]
    state = tmp_path / "state.json"; state.write_text(json.dumps(records), encoding="ascii")
    try:
        completed = _stop_with_state(state)
        assert completed.returncode == 0, completed.stderr
        assert not state.exists()
    finally:
        _cleanup([record["pid"] for record in records])


@requires_windows_powershell_51
def test_stop_retains_only_ownership_mismatch_after_partial_shutdown(tmp_path):
    records = _spawn_disposable(2)
    records[1]["start_time"] = "2000-01-01T00:00:00.0000000Z"
    state = tmp_path / "state.json"; state.write_text(json.dumps(records), encoding="ascii")
    try:
        completed = _stop_with_state(state)
        assert completed.returncode != 0
        remaining = json.loads(state.read_text(encoding="ascii"))
        assert remaining["pid"] == records[1]["pid"]
    finally:
        _cleanup([record["pid"] for record in records])
