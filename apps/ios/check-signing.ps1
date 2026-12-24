# Windows only. Local preflight, no network requests and no persisted private keys.
param([string]$Directory = (Join-Path $env:LOCALAPPDATA 'JavArchive\Signing'))
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Security
$profiles = @(Get-ChildItem -LiteralPath $Directory -File -Filter '*.mobileprovision')
$archives = @(Get-ChildItem -LiteralPath $Directory -File -Filter '*.p12')
if ($archives.Count -ne 1 -or $profiles.Count -ne 1) {
    throw 'Select a folder containing exactly one .p12 and one .mobileprovision.'
}
$cms = [System.Security.Cryptography.Pkcs.SignedCms]::new()
$cms.Decode([IO.File]::ReadAllBytes($profiles[0].FullName))
$cms.CheckSignature($true)
$store = [System.Security.Cryptography.X509Certificates.X509Certificate2Collection]::new()
$password = Read-Host -AsSecureString 'P12 password (stays on this PC)'
try {
    $options = [System.Security.Cryptography.X509Certificates.X509KeyStorageFlags]::EphemeralKeySet
    # PowerShell can bind a SecureString to the string overload as its type name.
    $store.Import($archives[0].FullName, [Net.NetworkCredential]::new('', $password).Password, $options)
    $now = Get-Date
    $valid = @($store | Where-Object { $_.HasPrivateKey -and $_.NotAfter -gt $now -and $_.NotBefore -le $now })
    if ($valid.Count -ne 1) { throw 'Expected one unexpired certificate with its private key.' }
    # Only the profile payload and the public certificate fingerprint go to local Python.
    $payload = @{
        profile = [Convert]::ToBase64String($cms.ContentInfo.Content)
        fingerprint = $valid[0].Thumbprint
    }
    $payload | ConvertTo-Json -Compress | python "$PSScriptRoot\sign-device.py" --check-profile
    if ($LASTEXITCODE -ne 0) { throw 'Signing profile validation failed.' }
} finally {
    foreach ($cert in $store) { $cert.Dispose() }
    $password.Dispose()
}
