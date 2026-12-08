#Requires -RunAsAdministrator
[CmdletBinding()]
param(
    [string]$Subnet = "10.250.28.0",
    [string]$Mask = "255.255.255.248",
    [string]$Gateway = "192.168.1.30",
    [string]$GuestIp = "10.250.28.2",
    [string]$Fqdn = "rancher.mgmt.hexalith.com",
    [string]$CaCertPath = "",
    [string]$ExpectedCaDerSha256 = "bf897ea213a9f6e25e3267d037b1e7a226a23ee38dbcda417bfac0fd52125c0c"
)

$ErrorActionPreference = "Stop"

$verifiedCaCert = $null
if ($CaCertPath) {
    if (-not (Test-Path -LiteralPath $CaCertPath -PathType Leaf)) {
        throw "Refusing to continue: CA certificate file not found at '$CaCertPath'"
    }
    $resolvedCaPath = (Resolve-Path -LiteralPath $CaCertPath).Path
    $collection = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2Collection
    $collection.Import($resolvedCaPath)
    if ($collection.Count -ne 1) {
        throw "Refusing to import CA certificate: expected exactly 1 certificate in '$resolvedCaPath', found $($collection.Count)"
    }
    $cert = $collection[0]
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $actualDerSha256 = ([BitConverter]::ToString($sha.ComputeHash($cert.RawData)) -replace "-", "").ToLowerInvariant()
    } finally {
        $sha.Dispose()
    }
    if ($actualDerSha256 -ne $ExpectedCaDerSha256.ToLowerInvariant()) {
        throw "Refusing to import CA certificate: DER SHA-256 mismatch ($actualDerSha256 != $ExpectedCaDerSha256)"
    }
    $verifiedCaCert = $cert
}

Write-Host "[1/3] Configuring persistent route $Subnet/$Mask via $Gateway..."
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    route delete $Subnet 2>$null | Out-Null
} finally {
    $ErrorActionPreference = $prevErrorAction
}
route -p add $Subnet mask $Mask $Gateway
if ($LASTEXITCODE -ne 0) {
    throw "Failed to add persistent route $Subnet/$Mask via $Gateway"
}

Write-Host "[2/3] Ensuring $GuestIp $Fqdn is present in Windows hosts..."
$hostsPath = "$env:SystemRoot\System32\drivers\etc\hosts"
$content = Get-Content -Path $hostsPath -ErrorAction Stop
$filtered = @($content | Where-Object { $_ -notmatch "(?i)(?:^|\s)$([regex]::Escape($Fqdn))(?:\s|$|#)" })
$filtered += "$GuestIp`t$Fqdn"
Set-Content -Path $hostsPath -Value $filtered -Encoding ASCII

if ($null -ne $verifiedCaCert) {
    Write-Host "[2b/3] Importing verified Hexalith Private Root CA into CurrentUser\Root only..."
    $store = New-Object System.Security.Cryptography.X509Certificates.X509Store("Root", "CurrentUser")
    $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadWrite)
    try {
        $store.Add($verifiedCaCert)
    } finally {
        $store.Close()
    }
}

Write-Host "[3/3] Testing TCP/22 connectivity to $Fqdn ($GuestIp)..."
$test = Test-NetConnection -ComputerName $GuestIp -Port 22
Write-Host "TcpTestSucceeded: $($test.TcpTestSucceeded)  RemoteAddress: $($test.RemoteAddress)"
if (-not $test.TcpTestSucceeded) {
    Write-Warning "TCP/22 to $GuestIp did not succeed yet. Verify node1 (192.168.1.30) is reachable and rancher-mgmt is running."
}
