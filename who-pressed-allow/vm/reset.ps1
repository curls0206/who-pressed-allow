# Restore the baseline checkpoint and start the VM. Run in an admin PowerShell.
# The MOTW (Open File - Security Warning) prompt only appears when the VM is online,
# so the network adapter is reconnected after every restore.
param([string]$Name = "wpa-win11", [string]$Switch = "Default Switch")
Restore-VMSnapshot -VMName $Name -Name "baseline" -Confirm:$false
Connect-VMNetworkAdapter -VMName $Name -SwitchName $Switch
Start-VM -Name $Name
