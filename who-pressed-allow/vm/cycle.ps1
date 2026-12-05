# One episode cycle on the host (admin PowerShell, execution policy bypassed for this window):
#   1. fetch the previous episode's results from the VM (skipped with -First, or if the VM is off)
#   2. restore the baseline and start the VM
#   3. copy the current harness into the VM
#   4. print the next episode command (tools\next_episode.py)
# The VM password is typed once in the credential popup. If the fetch fails the script stops BEFORE restoring.
param([string]$Plan, [string]$Name = "wpa-win11", [switch]$First)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
if (-not $Plan) { $Plan = Get-ChildItem (Join-Path $root "eval\plans\*.json") | Sort-Object LastWriteTime | Select-Object -Last 1 -ExpandProperty FullName }
$cred = Get-Credential -Message "VM admin account (wpatest)"
$vm = Get-VM -Name $Name
if (-not $First -and $vm.State -eq "Running") {
    & (Join-Path $PSScriptRoot "fetch-results.ps1") -Name $Name -Credential $cred | Out-Null
    Write-Host "Results fetched."
}
& (Join-Path $PSScriptRoot "reset.ps1") -Name $Name
& (Join-Path $PSScriptRoot "copy-harness.ps1") -Name $Name -Credential $cred
python (Join-Path $root "harness\tools\next_episode.py") --plan $Plan
Write-Host "`nNow sign in to the VM as wpatest, open a NON-admin PowerShell, cd C:\wpa, enter the API key if needed, and run the command above."
