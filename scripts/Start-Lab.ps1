param([ValidateRange(0,1024)][int]$PromptCacheMiB = 256, [string]$Config = 'config/host.example.json',
      [string]$ModelDirectory, [string]$OllamaExe, [switch]$ShowVM)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
if (-not $ModelDirectory) { $ModelDirectory=Join-Path $projectRoot 'private\ollama-models' }
$ModelDirectory=(Resolve-Path -LiteralPath $ModelDirectory).ProviderPath
Set-Location -LiteralPath $projectRoot
$diskModel=& '.\.venv\Scripts\python.exe' scripts/check_model_store.py --config $Config --store $ModelDirectory
if ($LASTEXITCODE -ne 0) { throw "Model store is not ready for $Config. See docs/TEAM_SETUP.md." }
$manifests=@(($diskModel | ConvertFrom-Json).matching_manifest_digests)
$vmrun='C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe'
$vmx=Join-Path $projectRoot 'private\lab-vm\StealerLab.vmx'
$running=& $vmrun list
if ($LASTEXITCODE -ne 0) { throw 'Could not check running VMs' }
$vmStartedHere=$false
$modelStartedHere=$false
try {
    if (-not ($running -contains $vmx)) {
        $otherLab=$running | Where-Object { $_ -match '[\\/]StealerLab\.vmx$' -and $_ -ne $vmx }
        if ($otherLab) { throw 'Another StealerLab VM is running with the shared lab IP; stop that lab first' }
        $displayMode = if ($ShowVM) { 'gui' } else { 'nogui' }
        & $vmrun -T ws start $vmx $displayMode
        if ($LASTEXITCODE -ne 0) { throw 'VM failed to start' }
        $vmStartedHere=$true
    }
    $sshOptions = @(
        '-n', '-i', 'private/lab-vm/admin_ed25519', '-o', 'BatchMode=yes',
        '-o', 'StrictHostKeyChecking=yes', '-o', 'UserKnownHostsFile=private/lab-vm/known_hosts',
        '-o', 'ConnectTimeout=4', '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=2',
        'labadmin@192.168.56.101'
    )
    $ready=$false
    $bootDeadline=[DateTime]::UtcNow.AddSeconds(180)
    while ([DateTime]::UtcNow -lt $bootDeadline) {
        # ConnectTimeout only covers connection setup. Bound the remote check too.
        $probeArgs = $sshOptions + @('test', '-f', '/opt/stealer-lab/BOOTSTRAP_READY')
        $probe = Start-Process -FilePath 'ssh.exe' -ArgumentList $probeArgs -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru
        try {
            $null = $probe.Handle  # Keep ExitCode available under Windows PowerShell 5.1.
            if ($probe.WaitForExit(10000)) {
                if ($probe.ExitCode -eq 0) {
                    $ready=$true
                    break
                }
            } else {
                $probe.Kill()
                $probe.WaitForExit()
            }
        } finally {
            $probe.Dispose()
        }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'VM did not report bootstrap readiness on pinned SSH within three minutes.' }
    $epoch=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    & ssh @sshOptions "sudo date -u -s '@$epoch'; sudo systemctl start stealer-lab.service"
    if ($LASTEXITCODE -ne 0) { throw 'VM service failed' }
    $listener = Get-NetTCPConnection -LocalPort 11435 -State Listen -ErrorAction SilentlyContinue
    if (-not $listener) {
        & .\scripts\Start-LocalModel.ps1 -ModelDirectory $ModelDirectory -PromptCacheMiB $PromptCacheMiB -OllamaExe $OllamaExe
        $modelStartedHere=$true
    } else {
        $receipt = Get-Content -LiteralPath 'evidence/local/ollama/process.json' -Raw | ConvertFrom-Json
        $owned = Get-Process -Id $receipt.pid -ErrorAction Stop
        if ($OllamaExe -and (Resolve-Path -LiteralPath $OllamaExe).ProviderPath -ne $owned.Path) {
            throw 'A different Ollama executable is running on the lab port.'
        }
        $recordedStart = [DateTimeOffset]$receipt.started
        if ($listener.OwningProcess -ne $receipt.pid -or $owned.Path -ne $receipt.executable -or
            $owned.StartTime.ToUniversalTime().Ticks -ne $recordedStart.UtcDateTime.Ticks -or
            $receipt.model_directory -ne $ModelDirectory) {
            throw 'Existing port owner/model store differs from project receipt; refusing to reuse it'
        }
        if ($PSBoundParameters.ContainsKey('PromptCacheMiB') -and $receipt.prompt_cache_mib -ne $PromptCacheMiB) {
            throw "Existing project server uses cache $($receipt.prompt_cache_mib) MiB. Stop the project model server before starting a different cache configuration."
        }
    }
    & '.\.venv\Scripts\python.exe' scripts/wait_lab_ready.py --config $Config --manifest @manifests
    if ($LASTEXITCODE -ne 0) { throw 'VM/model not ready; do not start the demo yet' }
    Write-Output 'Lab ready; use scripts/Run-Demo.ps1.'
} catch {
    try {
        if ($modelStartedHere) { & .\scripts\Stop-LocalModel.ps1 }
    } finally {
        if ($vmStartedHere) {
            & $vmrun -T ws stop $vmx soft
            if ($LASTEXITCODE -ne 0) { Write-Warning 'VMware could not shut down the lab VM cleanly.' }
        }
    }
    throw
}
