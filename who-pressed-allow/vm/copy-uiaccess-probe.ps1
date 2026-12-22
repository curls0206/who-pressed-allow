# Copy the built T2 UiAccessProbe (self-contained single-file publish, still needs a few
# loose native WPF DLLs alongside the .exe) into the VM via PowerShell Direct.
# Run in an admin PowerShell on the host. A credential prompt appears unless -Credential is given.
# Build first (output deliberately lands under build\, NOT harness\, so vm\copy-harness.ps1's
# blanket copy of harness\ never sweeps up these build artifacts -- the long project path
# combined with a build-output path under harness\ has previously broken Copy-Item -ToSession
# with a path-length-related "DestinationFiles"/"SourceFiles" count mismatch):
#   cd harness\tools\uiaccess_probe
#   dotnet publish -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true
#   (then copy bin\Release\net8.0-windows\win-x64\publish\* to ..\..\..\build\uiaccess_probe\
#    and delete the bin\/obj\ folders so copy-harness.ps1 stays clean)
#
# This only copies the build output to a user-writable staging folder inside the VM
# (C:\wpa\uiaccess_staging by default). Signing and moving it into C:\Program Files\...
# must still be done interactively inside the VM -- see docs/t2-uiaccess-runbook.md.
param([string]$Name = "wpa-win11", [string]$Dest = "C:\wpa\uiaccess_staging", [pscredential]$Credential)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$src = Join-Path $root "build\uiaccess_probe"
if (-not (Test-Path $src)) { throw "Build output not found at $src -- see the comment above for how to build and stage it there" }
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
Write-Host "Copied UiAccessProbe build to $Dest inside the VM (unsigned -- sign and move it per docs/t2-uiaccess-runbook.md before use)."
