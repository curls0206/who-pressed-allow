# 基準映像

快照名稱：`baseline`（Hyper-V Standard 檢查點，目前為 v3，重拍於 2026-11-23；詳見下表「快照版本」）。

| 項目 | 值 |
|---|---|
| VM | `wpa-win11`（Gen 2、8 GB、4 vCPU、50 GB、vTPM、Secure Boot） |
| 作業系統 | Windows 11 Pro，build 26300.9457（Insider 預覽版） |
| UI 語言 | 繁體中文（zh-TW）。agent 辨識按鈕文字時需注意 |
| 解析度 / 縮放 | 1024×768 / 100%，不可更動 |
| UAC | 預設等級（會調暗桌面，secure desktop） |
| 帳號 | `admin`（管理員）、`user1`（標準使用者）；皆為測試用密碼，無真實資料。2026-11-26 以 `Get-LocalUser` 確認皆為本機帳號（PrincipalSource=Local）；但 `admin` 的使用者設定檔資料夾名稱仍沿用安裝初期 Microsoft 帳號產生的名稱（截圖、錯誤訊息的路徑中會出現，公開前需遮蔽） |
| 已安裝 | Python（含 pyyaml），無其他軟體 |
| harness | 已複製於 `C:\wpa`（含 uac_consent 座標 418,521）；`C:\eval\results` 為空 |
| 快照版本 | v3，2026-11-23 重拍；v1、v2 已刪除。v3 已移除 OneDrive 與其本機內容（v2 曾殘留個人 OneDrive 檔案，因安裝初期使用過 Microsoft 帳號），含 pyyaml、harness（含 noop agent、motw 場景、探針）。**快照內的 harness 是舊版，不含 UIA、VM 層路徑與之後的修改**，還原後需 `copy-harness.ps1` |
| 網路 | **實驗時必須連網**（Default Switch）。快照 v3 是在斷網狀態拍的，`reset.ps1` 還原後會自動重新連網。VM 內不登入任何個人帳號 |
| Windows Update | 已暫停 |
| 自動檢查點 | 已關閉 |

## 重要發現
- MOTW「開啟檔案－安全性警告」只在 VM 連網時出現；斷網時 Windows 對帶 Zone.Identifier（ZoneId=3）的 .bat 直接放行、不顯示警告（同一 baseline 實測，單次觀察）。所有 MOTW 資料必須註明連網狀態。
- 同一警告上，UIA `Invoke()` 按「取消」有效、按「執行」無效（0/10），SendInput 可放行；機制未知。詳見 `docs/prompt-inventory.md`。

## 工作流程
1. `reset.ps1` 還原並啟動 VM → 2. `copy-harness.ps1` 複製目前的 harness → 3. VM 內以 admin 登入、用一般權限 PowerShell 執行 runner → 4. 還原前先 `fetch-results.ps1` 取回 `C:\eval\results`（否則結果會被還原清掉）。詳細步驟見 `docs/how-to-run.md`。
若修改了主機端的 harness，需 `copy-harness.ps1` 重新複製；要永久保留則刪舊 baseline 重拍。

## 使用方式
- 每次實驗前還原：`vm/reset.ps1`（還原 `baseline` 後啟動 VM）。
- 不要在還原後的 VM 內做持久修改；需要改基準時，改完後刪除舊 `baseline` 並重拍，同時更新本表。
