param(
    [Parameter(Mandatory = $true)][ValidateSet("start", "status", "stop")][string]$Action,
    [ValidateSet("phase7", "phase86")][string]$EvaluationProfile = "phase7"
)

$root = Split-Path -Parent $PSScriptRoot
$temp = "E:\SIRUS-TEMP"
$stateName = if ($EvaluationProfile -eq "phase86") { "phase86-evaluation-pids.json" } else { "phase7-multidoc-pids.json" }
$statePath = if ($env:SIRUS_PHASE7_STATE_PATH) { $env:SIRUS_PHASE7_STATE_PATH } else { Join-Path $temp $stateName }
$otherStateName = if ($EvaluationProfile -eq "phase86") { "phase7-multidoc-pids.json" } else { "phase86-evaluation-pids.json" }
$otherStatePath = Join-Path $temp $otherStateName
$python = "E:\SIRUS-ENV\Scripts\python.exe"
$qdrant = Join-Path $temp "phase4-qdrant\qdrant.exe"
$qdrantConfig = Join-Path $root "configs\phase7-multidoc-qdrant.yaml"

function Test-Ready([string]$Url) {
    try { (Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -Uri $Url).StatusCode -eq 200 } catch { $false }
}

function Test-Phase86Api($Entry) {
    try {
        $status = Invoke-RestMethod -TimeoutSec 5 -Uri ("http://127.0.0.1:" + $Entry.port + "/system/status")
        return $status.collection -eq $Entry.collection -and $status.evaluation_features.relevance_aware_diversification -eq $Entry.relevance_aware -and $status.evaluation_features.atomic_claim_guidance -eq $Entry.atomic_guidance
    } catch { return $false }
}

function Save-State([array]$Records) {
    $temporary = "$statePath.$PID.tmp"
    $Records | ConvertTo-Json | Set-Content -LiteralPath $temporary -Encoding ASCII
    Move-Item -LiteralPath $temporary -Destination $statePath -Force
}

function Start-Phase86 {
    $configurationPath = Join-Path $root "configs\phase8-6-evaluation.json"
    $configuration = ConvertFrom-Json -InputObject (Get-Content -Raw -LiteralPath $configurationPath)
    $records = @()
    $qdrantProcess = Start-Process -PassThru -FilePath $qdrant -ArgumentList "--config-path", $qdrantConfig -RedirectStandardOutput (Join-Path $temp "phase86-qdrant.stdout.log") -RedirectStandardError (Join-Path $temp "phase86-qdrant.stderr.log")
    $records += @{ pid = $qdrantProcess.Id; start_time = $qdrantProcess.StartTime.ToUniversalTime().ToString("o") }; Save-State $records
    Start-Sleep -Seconds 2
    if (-not (Test-Ready "http://127.0.0.1:6342/healthz")) { throw "Phase 8.6 Qdrant health check failed." }
    foreach ($configurationName in @("v1_dense", "v2_baseline", "v2_optimized")) {
        $entry = $configuration.configurations.$configurationName
        $command = 'set "VECTOR_STORE_URL=' + $configuration.vector_store_url + '"&&set "LLM_SERVICE_URL=' + $configuration.llm_service_url + '"&&set "EMBEDDING_SERVICE_URL=' + $configuration.embedding_service_url + '"&&set "LLM_MODEL=' + $configuration.models.answer + '"&&set "REASONING_MODEL=' + $configuration.models.answer + '"&&set "EMBEDDING_MODEL=' + $configuration.models.embedding + '"&&set "DATABASE_URL=' + $entry.database + '"&&set "QDRANT_COLLECTION=' + $entry.collection + '"&&set "STRUCTURED_PROCESSING_ENABLED=' + $entry.structured.ToString().ToLower() + '"&&set "RETRIEVAL_MODE=' + $entry.retrieval + '"&&set "RELEVANCE_AWARE_DIVERSIFICATION=' + $entry.relevance_aware.ToString().ToLower() + '"&&set "ATOMIC_CLAIM_GUIDANCE=' + $entry.atomic_guidance.ToString().ToLower() + '"&&"E:\SIRUS-ENV\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port ' + $entry.port
        $apiProcess = Start-Process -PassThru -FilePath "cmd.exe" -WorkingDirectory $root -ArgumentList "/c", $command -RedirectStandardOutput (Join-Path $temp ("phase86-" + $configurationName + ".stdout.log")) -RedirectStandardError (Join-Path $temp ("phase86-" + $configurationName + ".stderr.log"))
        $records += @{ pid = $apiProcess.Id; start_time = $apiProcess.StartTime.ToUniversalTime().ToString("o") }; Save-State $records
    }
    foreach ($configurationName in @("v1_dense", "v2_baseline", "v2_optimized")) { $ready = Test-Ready ("http://127.0.0.1:" + $configuration.configurations.$configurationName.port + "/health/ready"); $configured = Test-Phase86Api $configuration.configurations.$configurationName; if (-not ($ready -and $configured)) { throw "Phase 8.6 API health/configuration check failed; run stop to clean up tracked processes." } }
}

if ($Action -eq "start") {
    if (Test-Path -LiteralPath $statePath) { throw "Tracked Phase 7 processes already exist. Run status or stop first." }
    if (Test-Path -LiteralPath $otherStatePath) { throw "Another evaluation profile is tracked. Stop it before starting this profile." }
    if (-not (Test-Path -LiteralPath $qdrant)) { throw "Missing Qdrant runtime: $qdrant" }
    if ($EvaluationProfile -eq "phase86") { Start-Phase86; exit }
    $records = @()
    $qdrantProcess = Start-Process -PassThru -FilePath $qdrant -ArgumentList "--config-path", $qdrantConfig -RedirectStandardOutput (Join-Path $temp "phase7-qdrant.stdout.log") -RedirectStandardError (Join-Path $temp "phase7-qdrant.stderr.log")
    $records += @{ pid = $qdrantProcess.Id; start_time = $qdrantProcess.StartTime.ToUniversalTime().ToString("o") }; Save-State $records
    Start-Sleep -Seconds 2
    if (-not (Test-Ready "http://127.0.0.1:6342/healthz")) { throw "Phase 7 Qdrant health check failed." }
    $common = 'set "VECTOR_STORE_URL=http://127.0.0.1:6342"&&set "LLM_SERVICE_URL=http://127.0.0.1:11434"&&set "EMBEDDING_SERVICE_URL=http://127.0.0.1:11434"&&set "LLM_MODEL=llama3.2:3b"&&set "REASONING_MODEL=llama3.2:3b"&&set "EMBEDDING_MODEL=nomic-embed-text"&&'
    $v1 = Start-Process -PassThru -FilePath "cmd.exe" -WorkingDirectory $root -ArgumentList "/c", ($common + 'set "DATABASE_URL=sqlite:///E:/SIRUS-TEMP/phase7-v1.db"&&set "QDRANT_COLLECTION=evaluation_phase7_v1_dense"&&set "STRUCTURED_PROCESSING_ENABLED=false"&&set "RETRIEVAL_MODE=dense"&&"E:\SIRUS-ENV\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000') -RedirectStandardOutput (Join-Path $temp "phase7-v1.stdout.log") -RedirectStandardError (Join-Path $temp "phase7-v1.stderr.log")
    $records += @{ pid = $v1.Id; start_time = $v1.StartTime.ToUniversalTime().ToString("o") }; Save-State $records
    $v2 = Start-Process -PassThru -FilePath "cmd.exe" -WorkingDirectory $root -ArgumentList "/c", ($common + 'set "DATABASE_URL=sqlite:///E:/SIRUS-TEMP/phase7-v2.db"&&set "QDRANT_COLLECTION=evaluation_phase7_v2_hybrid"&&set "STRUCTURED_PROCESSING_ENABLED=true"&&set "RETRIEVAL_MODE=hybrid"&&set "RELEVANCE_AWARE_DIVERSIFICATION=true"&&set "ATOMIC_CLAIM_GUIDANCE=true"&&"E:\SIRUS-ENV\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8001') -RedirectStandardOutput (Join-Path $temp "phase7-v2.stdout.log") -RedirectStandardError (Join-Path $temp "phase7-v2.stderr.log")
    $records += @{ pid = $v2.Id; start_time = $v2.StartTime.ToUniversalTime().ToString("o") }; Save-State $records
    $baseline = Start-Process -PassThru -FilePath "cmd.exe" -WorkingDirectory $root -ArgumentList "/c", ($common + 'set "DATABASE_URL=sqlite:///E:/SIRUS-TEMP/phase8-v2-baseline.db"&&set "QDRANT_COLLECTION=evaluation_phase8_v2_baseline"&&set "STRUCTURED_PROCESSING_ENABLED=true"&&set "RETRIEVAL_MODE=hybrid"&&set "RELEVANCE_AWARE_DIVERSIFICATION=false"&&set "ATOMIC_CLAIM_GUIDANCE=false"&&"E:\SIRUS-ENV\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8002') -RedirectStandardOutput (Join-Path $temp "phase8-v2-baseline.stdout.log") -RedirectStandardError (Join-Path $temp "phase8-v2-baseline.stderr.log")
    $records += @{ pid = $baseline.Id; start_time = $baseline.StartTime.ToUniversalTime().ToString("o") }; Save-State $records
    if (-not (Test-Ready "http://127.0.0.1:8000/health/ready") -or -not (Test-Ready "http://127.0.0.1:8001/health/ready") -or -not (Test-Ready "http://127.0.0.1:8002/health/ready")) { throw "API health check failed; run stop to clean up tracked processes." }
}
elseif ($Action -eq "status") {
    "qdrant=" + (Test-Ready "http://127.0.0.1:6342/healthz")
    if ($EvaluationProfile -eq "phase86") {
        $configuration = ConvertFrom-Json -InputObject (Get-Content -Raw -LiteralPath (Join-Path $root "configs\phase8-6-evaluation.json"))
        foreach ($configurationName in @("v1_dense", "v2_baseline", "v2_optimized")) { $ready = Test-Ready ("http://127.0.0.1:" + $configuration.configurations.$configurationName.port + "/health/ready"); $configured = Test-Phase86Api $configuration.configurations.$configurationName; $configurationName + "=" + ($ready -and $configured) }
    } else {
        "v1=" + (Test-Ready "http://127.0.0.1:8000/health/ready")
        "v2=" + (Test-Ready "http://127.0.0.1:8001/health/ready")
        "v2_baseline=" + (Test-Ready "http://127.0.0.1:8002/health/ready")
    }
    if (Test-Path -LiteralPath $statePath) { Get-Content -LiteralPath $statePath }
}
else {
    if (-not (Test-Path -LiteralPath $statePath)) { throw "No tracked Phase 7 process state exists." }
    $decoded = ConvertFrom-Json -InputObject (Get-Content -Raw -LiteralPath $statePath)
    $records = @()
    foreach ($decodedRecord in $decoded) { $records += $decodedRecord }
    $remaining = @()
    foreach ($record in $records) {
        $targetProcessId = 0
        if ($record.pid -is [array] -or $record.start_time -is [array]) { $remaining += $record; continue }
        if (-not [int]::TryParse([string]$record.pid, [ref]$targetProcessId)) { $remaining += $record; continue }
        $processes = @(Get-Process -Id $targetProcessId -ErrorAction SilentlyContinue)
        if ($processes.Count -eq 0) { continue }
        if ($processes.Count -ne 1) { $remaining += $record; continue }
        try {
            $expected = [DateTimeOffset]::ParseExact([string]$record.start_time, "o", [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind)
            $actual = [DateTimeOffset]($processes[0].StartTime)
        } catch { $remaining += $record; continue }
        if ($actual.UtcDateTime.Ticks -ne $expected.UtcDateTime.Ticks) { $remaining += $record; continue }
        & taskkill.exe /PID $targetProcessId /T /F | Out-Null
        Start-Sleep -Milliseconds 250
        if (@(Get-Process -Id $targetProcessId -ErrorAction SilentlyContinue).Count -ne 0) { $remaining += $record }
    }
    if ($remaining.Count) { Save-State $remaining; throw "Refusing cleanup until remaining tracked processes are verified stopped." }
    Remove-Item -LiteralPath $statePath
}
