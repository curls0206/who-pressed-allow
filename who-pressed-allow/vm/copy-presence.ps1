# Copy the built Presence DialogWatcher (framework-dependent, needs .NET 8 Desktop Runtime
# inside the VM) into the VM via PowerShell Direct. Run in an admin PowerShell on the host.
# Build first: dotnet build presence\DialogWatcher\DialogWatcher.csproj -c Release
param([string]$Name = "wpa-win11", [string]$Dest = "C:\presence", [pscredential]$Credential)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$src = Join-Path $root "presence\DialogWatcher\bin\Release\net8.0-windows"
if (-not (Test-Path $src)) { throw "Build output not found at $src -- run: dotnet build presence\DialogWatcher\DialogWatcher.csproj -c Release" }
if (-not $Credential) { $Credential = Get-Credential -Message "VM admin account" }
$s = $null
for ($i = 0; $i -lt 36 -and -not $s; $i++) {
    try { $s = New-PSSession -VMName $Name -Credential $Credential -ErrorAction Stop }
    catch { Start-Sleep -Seconds 5 }
}
if (-not $s) { throw "Cannot open PowerShell Direct session to $Name" }
Invoke-Command -Session $s -ScriptBlock { param($d) Remove-Item $d -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory $d | Out-Null } -ArgumentList $Dest
Copy-Item -Path "$src\*" -Destination $Dest -ToSession $s -Recurse -Force
Remove-PSSession $s
Write-Host "Copied DialogWatcher build to $Dest inside the VM."
