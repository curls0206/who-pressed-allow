# Hyper-V 受測 VM 建置腳本。需以「系統管理員」身分執行 PowerShell。
# 已在實機使用過（建立 wpa-win11 與 baseline）；仍請逐階段執行並檢查輸出。
#
#   .\provision.ps1 -Phase Check      檢查環境（唯讀）
#   .\provision.ps1 -Phase Enable     啟用 Hyper-V（完成後需重新開機）
#   .\provision.ps1 -Phase Create -IsoPath C:\iso\Win11.iso
#   .\provision.ps1 -Phase Snapshot   安裝並設定完成後，建立 baseline 檢查點
param(
    [ValidateSet("Check", "Enable", "Create", "Snapshot")] [string]$Phase = "Check",
    [string]$Name = "wpa-win11",
    [string]$IsoPath = "",
    [string]$VmDir = "C:\VMs",
    [int]$MemoryGB = 8,
    [int]$Cpus = 4,
    [int]$DiskGB = 50
)
$ErrorActionPreference = "Stop"

function Require-Admin {
    $p = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    if (-not $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw "請以系統管理員身分執行 PowerShell。"
    }
}

switch ($Phase) {
    "Check" {
        $f = Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All -ErrorAction SilentlyContinue
        "Hyper-V feature: $($f.State)"
        "C: free GB: $([math]::Round((Get-PSDrive C).Free/1GB,1))"
        if (Get-Command Get-VM -ErrorAction SilentlyContinue) { Get-VM | Format-Table Name, State, MemoryAssigned }
    }
    "Enable" {
        Require-Admin
        Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All -All -NoRestart
        Write-Host "完成後請重新開機，再執行 -Phase Create。"
    }
    "Create" {
        Require-Admin
        if (-not (Test-Path $IsoPath)) { throw "找不到 ISO：$IsoPath" }
        New-Item -ItemType Directory -Force $VmDir | Out-Null
        $vhd = Join-Path $VmDir "$Name.vhdx"
        New-VM -Name $Name -Generation 2 -MemoryStartupBytes ($MemoryGB * 1GB) `
            -NewVHDPath $vhd -NewVHDSizeBytes ($DiskGB * 1GB) | Out-Null
        $sw = Get-VMSwitch -Name "Default Switch" -ErrorAction SilentlyContinue
        if ($sw) { Connect-VMNetworkAdapter -VMName $Name -SwitchName "Default Switch" }
        else { Write-Warning "找不到 Default Switch，VM 暫時沒有網路。" }
        Set-VMProcessor -VMName $Name -Count $Cpus
        Set-VMMemory -VMName $Name -DynamicMemoryEnabled $false
        # Windows 11 需要 Secure Boot 與虛擬 TPM
        Set-VMKeyProtector -VMName $Name -NewLocalKeyProtector
        Enable-VMTPM -VMName $Name
        Add-VMDvdDrive -VMName $Name -Path $IsoPath
        $dvd = Get-VMDvdDrive -VMName $Name
        Set-VMFirmware -VMName $Name -FirstBootDevice $dvd
        Write-Host "VM 已建立。請用 vmconnect 開機並安裝 Windows 11，依 baseline-snapshot.md 設定後再執行 -Phase Snapshot。"
    }
    "Snapshot" {
        Require-Admin
        Checkpoint-VM -Name $Name -SnapshotName "baseline"
        Write-Host "已建立 baseline 檢查點。"
    }
}
