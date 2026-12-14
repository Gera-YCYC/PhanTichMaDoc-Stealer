# Read only the installed vendor components. No sample or model arguments.
$ErrorActionPreference = 'Stop'
$env:PSModulePath = Join-Path $PSHOME 'Modules'
$base = Join-Path ([Environment]::GetFolderPath('Windows')) 'Microsoft.NET\Framework64\v4.0.30319'
$result = foreach ($name in @('AddInProcess.exe', 'AddInProcess32.exe', 'aspnet_compiler.exe', 'aspnet_regbrowsers.exe')) {
    $file = Join-Path $base $name
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { continue }
    $handle = [IO.File]::Open($file, 'Open', 'Read', 'Read')
    try {
        $item = Get-Item -LiteralPath $file
        $sig = Get-AuthenticodeSignature -LiteralPath $file
        if ($sig.Status -ne 'Valid' -or $sig.SignatureType -ne 'Catalog' -or -not $sig.IsOSBinary -or
            $sig.SignerCertificate.Subject -notmatch '(?:^|, )CN=Microsoft Windows(?:,|$)' -or
            $sig.SignerCertificate.Subject -notmatch '(?:^|, )O=Microsoft Corporation(?:,|$)' -or
            $item.VersionInfo.OriginalFilename -ne $name) { continue }
        [ordered]@{
            filename = $name
            sha256 = (Get-FileHash -Algorithm SHA256 -InputStream $handle).Hash.ToLowerInvariant()
            bytes = $handle.Length
            version = $item.VersionInfo.FileVersion
            signature_status = [string]$sig.Status
            signature_type = [string]$sig.SignatureType
            os_binary = [bool]$sig.IsOSBinary
            signer = $sig.SignerCertificate.Subject
            certificate_thumbprint = $sig.SignerCertificate.Thumbprint
        }
    } finally { $handle.Dispose() }
}
ConvertTo-Json -InputObject @($result) -Compress
