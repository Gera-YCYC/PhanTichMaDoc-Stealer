param([Parameter(Mandatory)][ValidateSet('Install','Open','Review')][string]$Mode)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8 = '1'
$python = '.\.venv\Scripts\python.exe'
function Run-Python {
    & $python @args
    if ($LASTEXITCODE) { throw 'Check the preceding message and docs/CAI_MAY_MOI.md.' }
}
if ($Mode -eq 'Install' -or $Mode -eq 'Review') {
    if (-not (Test-Path $python)) {
        & py -3.11 -m venv .venv
        if ($LASTEXITCODE) { throw 'Install Python 3.11 x64 with the py launcher.' }
    }
    Run-Python -m pip install -r requirements-host.txt pycdlib==1.14.0
    if ($Mode -eq 'Review') {
        Run-Python -m lab_web.server --history-only --open-browser
        return
    }
    Run-Python -m scripts.prepare_win10
    & .\scripts\Setup-WebModel.ps1
    Write-Host 'Mount private\win10\StealerLab-Win10.iso inside the offline Win10 guest.'
    Write-Host 'Run MO-VM.CMD on its CD, then run 2-Mo-Win10.cmd on this PC.'
    return
}
if (-not (Test-Path 'private\win10\lab.token') -or -not (Test-Path $python)) {
    throw 'Run 1-Cai-Win10.cmd first.'
}
$hostIP = Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.InterfaceAlias -match 'VMnet1$' -and $_.IPAddress -eq '192.168.56.1' -and $_.PrefixLength -eq 24
}
if (-not $hostIP) { throw 'Set VMnet1 to host-only 192.168.56.1/24. See docs/CAI_MAY_MOI.md.' }
if (Get-NetTCPConnection -LocalPort 4180 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 4180 is occupied. Close the previous web session first.'
}
Run-Python scripts/check_model_store.py --config config/host.web.example.json --store private/ollama-models
Write-Host 'Waiting for the Windows VM. Run MO-VM.CMD in its CD drive.'
& .\scripts\Start-LocalModel.ps1 -PromptCacheMiB 0
try {
    Run-Python scripts/wait_lab_ready.py --config config/host.web.example.json --token-file private/win10/lab.token
    Run-Python -m lab_web.server --managed-lab --win10 --open-browser
} finally {
    & .\scripts\Stop-LocalModel.ps1
    Write-Host 'In the VM press Ctrl+C in MO-VM.CMD, then shut down the guest.'
}
