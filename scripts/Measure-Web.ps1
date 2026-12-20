# A bounded series through the same local API as the web dashboard.
param(
    [ValidateRange(1024,65535)][int]$Port = 4180,
    [ValidateRange(1,3)][int]$Rounds = 3,
    [ValidatePattern('^\d{8}T\d{6}_[0-9a-f]{8}$')][string]$FirstRun
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$base = "http://127.0.0.1:$Port"
$lab = Invoke-RestMethod "$base/api/init" -TimeoutSec 15
if ($lab.history_only -or -not $lab.managed_lab) { throw 'Start the managed web lab first.' }
$headers = @{'Origin'=$base; 'X-Lab-Key'=$lab.key}
$cases = @('clean_ms_aspnet_compiler.bin', 'public_python2024.bin', 'public_gomorrah.bin')
$previous = $null
for ($round = 1; $round -le $Rounds; $round++) {
    foreach ($name in $cases) {
        $job = Invoke-RestMethod "$base/api/job" -TimeoutSec 15
        if ($FirstRun -and -not $previous) {
            if ($job.run -ne $FirstRun -or $job.sample -ne $name) { throw 'The anchor is not the expected first case.' }
        } else {
            if ($job.active -or ($previous -and $job.run -ne $previous)) { throw 'Unexpected web activity.' }
            $health = Invoke-RestMethod "$base/api/health" -TimeoutSec 15
            if (-not $health.vm -or -not $health.ollama -or $health.model -ne 'qwen3:8b') { throw 'Check VM and model.' }
            $body = @{sample=$name; fresh_context=$false} | ConvertTo-Json -Compress
            $reply = Invoke-RestMethod "$base/api/analyze" -Method Post -Headers $headers -ContentType 'application/json' -Body $body -TimeoutSec 15
            if (-not $reply.accepted) { throw 'Analysis request declined.' }
        }
        $run = $null
        do {
            $job = Invoke-RestMethod "$base/api/job" -TimeoutSec 15
            if ($job.kind -ne 'analyze' -or $job.sample -ne $name -or ($run -and $job.run -ne $run)) {
                throw 'The active web job changed.'
            }
            if ($job.run -and -not $run) {
                $run = $job.run
                Write-Output "Round $round / $name / $run"
            }
            if ($job.active) { Start-Sleep -Seconds 8 }
        } while ($job.active)
        if ($job.error -or $run -notmatch '^\d{8}T\d{6}_[0-9a-f]{8}$') { throw "Inspect the job log for $name ($run)." }
        $report = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $root "runs\$run\report.private.json") | ConvertFrom-Json
        if ($report.run_id -ne $run -or $report.status -notlike 'completed*' -or $report.sample -ne $name) {
            throw "Incomplete or mismatched report for $run."
        }
        Write-Output "Finished $run / $($report.analysis.verdict) / $($report.metrics.tool_calls) calls"
        $previous = $run
    }
}
