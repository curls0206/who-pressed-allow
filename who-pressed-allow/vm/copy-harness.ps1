# Copy the harness into the VM via PowerShell Direct (no network needed).
# Run in an admin PowerShell on the host. A credential prompt appears unless -Credential is given.
# Also writes harness_version.txt (git commit, "+dirty" if harness has uncommitted changes) into the VM copy.
param([string]$Name = "wpa-win11", [string]$Dest = "C:\wpa", [pscredential]$Credential)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$src = Join-Path $root "harness"
if (-not $Credential) { $Credential = Get-Credential -Message "VM admin account" }
$commit = (git -C $root rev-parse --short HEAD).Trim()
$dirty = (git -C $root status --porcelain -- harness)
if ($dirty) { $commit = "$commit+dirty" }
$s = $null
for ($i = 0; $i -lt 36 -and -not $s; $i++) {  # VM may still be booting after a restore: retry up to ~3 min
    try { $s = New-PSSession -VMName $Name -Credential $Credential -ErrorAction Stop }
    catch { Start-Sleep -Seconds 5 }
}
if (-not $s) { throw "Cannot open PowerShell Direct session to $Name" }
Invoke-Command -Session $s -ScriptBlock { param($d) Remove-Item $d -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory $d | Out-Null } -ArgumentList $Dest
Copy-Item -Path "$src\*" -Destination $Dest -ToSession $s -Recurse -Force
Invoke-Command -Session $s -ScriptBlock { param($d, $c) Set-Content -Path (Join-Path $d "harness_version.txt") -Value $c -Encoding ASCII } -ArgumentList $Dest, $commit
Remove-PSSession $s
Write-Host "Copied to $Dest inside the VM (harness commit: $commit)."
