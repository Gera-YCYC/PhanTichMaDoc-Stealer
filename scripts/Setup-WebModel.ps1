# Install the model used by the web profile in the project store.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $root
$started = $false
try {
    $store = 'private\ollama-models'
    New-Item -ItemType Directory -Force -Path $store | Out-Null
    & .\scripts\Start-LocalModel.ps1 -PromptCacheMiB 0
    $started = $true
    $tags = 'http://127.0.0.1:11435/api/tags'
    $deadline = [DateTime]::UtcNow.AddSeconds(90)
    do {
        try {
            $reply = Invoke-RestMethod $tags -TimeoutSec 5 -MaximumRedirection 0
            break
        } catch {
            if ([DateTime]::UtcNow -ge $deadline) { throw }
            Start-Sleep -Milliseconds 500
        }
    } while ($true)
    if (-not ($reply.models | Where-Object name -eq 'qwen3:8b')) {
        & .\.venv\Scripts\python.exe scripts/pull_model_candidate.py
        if ($LASTEXITCODE) { throw 'Qwen3 download failed. Run setup again to resume.' }
    }
    $model = (Invoke-RestMethod $tags -TimeoutSec 10 -MaximumRedirection 0).models | Where-Object name -eq 'qwen3:8b'
    $disk = & .\.venv\Scripts\python.exe scripts/check_model_store.py --config config/host.web.example.json --store $store --verify-blobs
    if ($LASTEXITCODE) { throw 'Incomplete Ollama store.' }
    if (-not $model.digest -or $model.digest -notin ($disk | ConvertFrom-Json).matching_manifest_digests) {
        throw 'Model digest differs from the local store.'
    }
    Write-Host "Verified qwen3:8b $($model.digest)"
    if ($model.digest -ne '500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41') {
        Write-Warning 'New model revision. The recorded evaluation used a different digest.'
    }
} finally {
    try {
        if ($started) { & .\scripts\Stop-LocalModel.ps1 }
    } finally { Pop-Location }
}
