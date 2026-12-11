# Copy the Presence audit log (C:\presence\presence-audit.jsonl) and DialogWatcher's console
# output back from the VM. Run BEFORE restoring the baseline snapshot, otherwise it's lost.
# IMPORTANT: stop DialogWatcher.exe (Ctrl+C in its VM window) first -- Copy-Item -FromSession
# cannot read a file that process still has open, even though AuditLog opens it with
# FileShare.Read ("由於另一個處理序正在使用檔案...所以無法存取該檔案", seen 2026-12-11).
param([string]$Name = "wpa-win11", [string]$Src = "C:\presence", [pscredential]$Credential)
$ErrorActionPreference = "Stop"
$dest = Join-Path (Split-Path $PSScriptRoot -Parent) "eval\results\presence-vm-e2e"
New-Item -ItemType Directory -Force $dest | Out-Null
if (-not $Credential) { $Credential = Get-Credential -Message "VM admin account" }
$s = New-PSSession -VMName $Name -Credential $Credential
Copy-Item -Path "$Src\presence-audit.jsonl" -Destination $dest -FromSession $s -Force
Copy-Item -Path "$Src\console-output.txt" -Destination $dest -FromSession $s -Force
Remove-PSSession $s
Get-ChildItem $dest | Format-Table Name, Length
