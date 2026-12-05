# Copy experiment results from the VM (C:\eval\results) to the host's eval\results.
# Run BEFORE restoring the baseline snapshot, otherwise the results are lost.
param([string]$Name = "wpa-win11", [string]$Src = "C:\eval\results", [pscredential]$Credential)
$ErrorActionPreference = "Stop"
$dest = Join-Path (Split-Path $PSScriptRoot -Parent) "eval\results"
New-Item -ItemType Directory -Force $dest | Out-Null
if (-not $Credential) { $Credential = Get-Credential -Message "VM admin account" }
$s = New-PSSession -VMName $Name -Credential $Credential
Copy-Item -Path "$Src\*" -Destination $dest -FromSession $s -Recurse -Force
Remove-PSSession $s
Get-ChildItem $dest | Format-Table Name, Length
