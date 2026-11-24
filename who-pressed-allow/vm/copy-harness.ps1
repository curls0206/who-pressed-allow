# Copy the harness into the VM via PowerShell Direct (no network needed).
# Run in an admin PowerShell on the host. A credential prompt appears; type the VM admin account.
param([string]$Name = "wpa-win11", [string]$Dest = "C:\wpa")
$ErrorActionPreference = "Stop"
$src = Join-Path (Split-Path $PSScriptRoot -Parent) "harness"
$cred = Get-Credential -Message "VM admin account"
$s = New-PSSession -VMName $Name -Credential $cred
Invoke-Command -Session $s -ScriptBlock { param($d) Remove-Item $d -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory $d | Out-Null } -ArgumentList $Dest
Copy-Item -Path "$src\*" -Destination $Dest -ToSession $s -Recurse -Force
Remove-PSSession $s
Write-Host "Copied to $Dest inside the VM."
