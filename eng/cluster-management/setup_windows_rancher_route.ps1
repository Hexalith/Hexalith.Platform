#Requires -RunAsAdministrator
[CmdletBinding()]
param(
    [string]$Subnet = "10.250.28.0",
    [string]$Mask = "255.255.255.248",
    [string]$Gateway = "192.168.1.30",
    [string]$GuestIp = "10.250.28.2",
    [string]$Fqdn = "rancher.mgmt.hexalith.com",
    [string]$CaCertPath = ""
)

$ErrorActionPreference = "Stop"

Write-Host "[1/3] Configuring persistent route $Subnet/$Mask via $Gateway..."
route delete $Subnet 2>$null | Out-Null
route -p add $Subnet mask $Mask $Gateway
if ($LASTEXITCODE -ne 0) {
    throw "Failed to add persistent route $Subnet/$Mask via $Gateway"
}

Write-Host "[2/3] Ensuring $GuestIp $Fqdn is present in Windows hosts..."
$hostsPath = "$env:SystemRoot\System32\drivers\etc\hosts"
$content = Get-Content -Path $hostsPath -ErrorAction Stop
$filtered = $content | Where-Object { $_ -notmatch "(?i)\b$([regex]::Escape($Fqdn))\b" }
$filtered += "$GuestIp`t$Fqdn"
Set-Content -Path $hostsPath -Value $filtered -Encoding ASCII

if ($CaCertPath -and (Test-Path -LiteralPath $CaCertPath)) {
    Write-Host "[2b/3] Importing Hexalith Private Root CA into LocalMachine\Root..."
    Import-Certificate -FilePath $CaCertPath -CertStoreLocation Cert:\LocalMachine\Root | Out-Null
}

Write-Host "[3/3] Testing TCP/22 connectivity to $Fqdn ($GuestIp)..."
$test = Test-NetConnection -ComputerName $GuestIp -Port 22
Write-Host "TcpTestSucceeded: $($test.TcpTestSucceeded)  RemoteAddress: $($test.RemoteAddress)"
if (-not $test.TcpTestSucceeded) {
    Write-Warning "TCP/22 to $GuestIp did not succeed yet. Verify node1 (192.168.1.30) is reachable and rancher-mgmt is running."
}
