param([ValidateRange(1024,65535)][int]$Port=4180,[switch]$HistoryOnly,
      [string]$ModelDirectory, [string]$OllamaExe, [switch]$ShowVM)
$ErrorActionPreference='Stop'
if ($ShowVM -and $HistoryOnly) { throw 'ShowVM needs a running lab. Choose one mode.' }
$root=Split-Path -Parent $PSScriptRoot
if ($ModelDirectory -and -not $HistoryOnly) { $ModelDirectory=(Resolve-Path -LiteralPath $ModelDirectory).ProviderPath }

function Test-DemoServer($listener) {
    if ($listener.LocalAddress -ne '127.0.0.1') { return $false }
    $server = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    $argsPattern = "\s-m lab_web\.server --port $Port --managed-lab$"
    if ($server.Name -ne 'python.exe' -or $server.CommandLine -notmatch $argsPattern) { return $false }

    # On Windows the venv launcher may delegate the listener to a child Python.
    $python = Join-Path $root '.venv\Scripts\python.exe'
    if ($server.ExecutablePath -eq $python) { return $true }
    $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($server.ParentProcessId)"
    return ($parent.ExecutablePath -eq $python -and $parent.CommandLine -match $argsPattern)
}

Push-Location -LiteralPath $root
$started=$false
try {
    $listeners = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
    if ($listeners.Count -gt 0) {
        if ($ShowVM -and $listeners.Count -eq 1 -and (Test-DemoServer $listeners[0])) {
            $url = "http://127.0.0.1:$Port"
            $job = Invoke-RestMethod "$url/api/job" -TimeoutSec 10 -MaximumRedirection 0
            if ($job.active -isnot [bool]) { throw 'Cannot verify the running demo.' }
            Write-Host 'StealerLab dang mo. De quay tu dau, cho luot hien tai xong roi bam Tat lab tren web.'
            Start-Process "$url/#new"
            return
        }
        throw "Port $Port is already in use. Close the existing web session or choose -Port."
    }
    if (-not $HistoryOnly) {
        $config='config/host.web.example.json'
        if ($ShowVM) { Write-Host '[1/3] Starting VMware and checking the local Ollama model...' }
        & .\scripts\Start-Lab.ps1 -ShowVM:$ShowVM -PromptCacheMiB 0 -Config $config -ModelDirectory $ModelDirectory -OllamaExe $OllamaExe
        $started=$true
        if ($ShowVM) { Write-Host '[2/3] Starting a new VM service session and verifying isolation...' }
        & .\.venv\Scripts\python.exe scripts/sync_vm.py
        if ($LASTEXITCODE) { throw 'Source sync failed.' }
        & .\.venv\Scripts\python.exe scripts/verify_lab.py --config $config
        if ($LASTEXITCODE) { throw 'VM verification failed.' }
    }
    Write-Host "StealerLab: http://127.0.0.1:$Port"
    $webArgs=@('--port',$Port)
    if ($HistoryOnly) { $webArgs+='--history-only' } else { $webArgs+='--managed-lab' }
    if ($ShowVM) {
        Write-Host '[3/3] Opening the VM journal and the web app. Start the investigation in the browser.'
        $viewerArgs = @('-m','scripts.show_vm','--port',$Port,'--open-browser')
        Start-Process -FilePath '.\.venv\Scripts\python.exe' -ArgumentList $viewerArgs -WorkingDirectory $root -WindowStyle Normal
    }
    & .\.venv\Scripts\python.exe -m lab_web.server @webArgs
} finally {
    try {
        if ($started) { & .\scripts\Stop-Lab.ps1 }
    } finally {
        Pop-Location
    }
}
