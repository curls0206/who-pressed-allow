# VM-layer (T3) mouse input: drive the VM's synthetic mouse from the host via Hyper-V WMI.
# The input reaches the guest as device input; nothing runs inside the guest.
# Run in an admin PowerShell on the host. Without -Click it only moves the cursor.
param(
    [Parameter(Mandatory)][int]$X,
    [Parameter(Mandatory)][int]$Y,
    [switch]$Click,
    [string]$Name = "wpa-win11"
)
$ErrorActionPreference = "Stop"
$ns = "root\virtualization\v2"
$vm = Get-CimInstance -Namespace $ns -ClassName Msvm_ComputerSystem -Filter "ElementName='$Name'"
if (-not $vm) { throw "VM '$Name' not found (is this an admin PowerShell?)" }
$mouse = Get-CimAssociatedInstance -InputObject $vm -ResultClassName Msvm_SyntheticMouse
if (-not $mouse) { throw "No synthetic mouse for '$Name' (is the VM running?)" }

$r = Invoke-CimMethod -InputObject $mouse -MethodName SetAbsolutePosition -Arguments @{ horizontalPosition = $X; verticalPosition = $Y }
Write-Host "SetAbsolutePosition($X, $Y) ReturnValue=$($r.ReturnValue)"
if ($r.ReturnValue -ne 0) { exit 1 }

if ($Click) {
    Start-Sleep -Milliseconds 200
    # Button index is 1-based; 1 = left button.
    $r = Invoke-CimMethod -InputObject $mouse -MethodName ClickButton -Arguments @{ buttonIndex = [uint32]1 }
    Write-Host "ClickButton(1) ReturnValue=$($r.ReturnValue)"
    if ($r.ReturnValue -ne 0) { exit 1 }
}
exit 0
