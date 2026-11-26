# Host side of the VM-layer input path (runner.py --input vmlayer).
# Watches the guest for click requests via PowerShell Direct and performs each click with
# the Hyper-V synthetic mouse (vm-click.ps1). Run in an admin PowerShell; stop with Ctrl+C.
# Restart it after restoring a checkpoint.
param([string]$Name = "wpa-win11", [string]$ReqDir = "C:\eval\vmreq")
$ErrorActionPreference = "Stop"
$cred = Get-Credential -Message "VM admin account"
$s = New-PSSession -VMName $Name -Credential $cred
try {
    Invoke-Command -Session $s -ScriptBlock {
        param($d)
        New-Item -ItemType Directory -Force $d | Out-Null
        Remove-Item "$d\*" -Force   # drop stale requests so they are never clicked
    } -ArgumentList $ReqDir
    Write-Host "Waiting for click requests from '$Name' (Ctrl+C to stop)..."

    while ($true) {
        $reqs = Invoke-Command -Session $s -ScriptBlock {
            param($d)
            Get-ChildItem $d -Filter "req_*.json" | ForEach-Object {
                [pscustomobject]@{ File = $_.Name; Body = (Get-Content $_.FullName -Raw) }
            }
        } -ArgumentList $ReqDir

        foreach ($r in $reqs) {
            if ($r.File -notmatch '^req_(\d+)\.json$') { continue }
            $id = $Matches[1]
            # Claim the request first; if the guest already withdrew it, do not click.
            $claimed = Invoke-Command -Session $s -ScriptBlock {
                param($p)
                try { Remove-Item $p -ErrorAction Stop; $true } catch { $false }
            } -ArgumentList "$ReqDir\$($r.File)"
            if (-not $claimed) { continue }

            $result = @{ ok = $false }
            try {
                # Guest data is untrusted: only two integers are taken from it.
                $j = $r.Body | ConvertFrom-Json
                $x = [int]$j.x
                $y = [int]$j.y
                & "$PSScriptRoot\vm-click.ps1" -X $x -Y $y -Click -Name $Name
                if ($LASTEXITCODE -eq 0) { $result = @{ ok = $true; x = $x; y = $y } }
                else { $result.error = "Hyper-V WMI call returned non-zero" }
            } catch {
                $result.error = "$($_.Exception.Message)"
                Write-Warning $result.error
            }
            Invoke-Command -Session $s -ScriptBlock {
                param($p, $v)
                Set-Content -Path $p -Value $v -Encoding UTF8
            } -ArgumentList "$ReqDir\done_$id.json", ($result | ConvertTo-Json -Compress)
        }
        Start-Sleep -Milliseconds 300
    }
} finally {
    Remove-PSSession $s
}
