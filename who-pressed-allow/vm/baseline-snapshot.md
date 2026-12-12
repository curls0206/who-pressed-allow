# 基準映像

快照名稱：`baseline`（Hyper-V Standard 檢查點，目前為 v5，2026-11-30 關機狀態拍攝）。舊版改名保留：`baseline-v3`（**RQ1 正式資料都是在這版、`admin` 帳號上量的**）、`baseline-v4`（移除 `admin` 前）。

| 項目 | 值 |
|---|---|
| VM | `wpa-win11`（Gen 2、8 GB、4 vCPU、50 GB、vTPM、Secure Boot） |
| 作業系統 | Windows 11 家用版，版本 26H2（OS 組建 26300.9457）。2026-12-12 於「設定 → Windows 更新 → Windows 預覽體驗計畫」查核，**未加入 Windows Insider Program**，之前文件裡的「Insider 預覽版」註記不準確，已更正 |
| UI 語言 | 繁體中文（zh-TW）。agent 辨識按鈕文字時需注意 |
| 解析度 / 縮放 | 1024×768 / 100%，不可更動 |
| UAC | 預設等級（會調暗桌面，secure desktop） |
| 帳號 | 實驗用 `wpatest`（本機管理員，中性名稱，2026-11-30 起）；`user1`（標準使用者）未使用。皆為測試用密碼，無真實資料。v5 已刪除舊帳號 `admin` 與其使用者資料夾，Windows「註冊擁有者」改為 `wpatest`。`baseline-v3`、`baseline-v4` 仍含舊帳號與個人資料，**不得分享這兩個快照或虛擬磁碟** |
| 已安裝 | Python 3.13.14（僅裝給 `wpatest`，位於其使用者資料夾）、pyyaml 6.0.4、anthropic 2.14.0（含相依套件）。已解除安裝 OneDrive。pyautogui 未內建，需要時再裝 |
| harness | 2026-11-30 複製於 `C:\wpa`（含 UIA、VM 層、函式庫輸入路徑）；`C:\eval\results` 為空 |
| 快照版本 | v5，2026-11-30。保留 `baseline-v3`、`baseline-v4`；v1、v2 已刪除 |
| 網路 | **實驗時必須連網**（Default Switch）。`reset.ps1` 還原後會自動連網。VM 內不登入任何個人帳號 |
| Windows Update | 已暫停 |
| 自動檢查點 | 已關閉 |

## v4 環境檢查（2026-11-30）
從 v4 還原一次、`wpatest` 一般權限（S-1-16-8192）、build 26300.9457。僅 SendInput：開啟檔案警告 noop 0/1、scripted 3/3；防火牆 noop 0/1、scripted 3/3；UAC 1 次 input_blocked。校準座標與 v3 相同且有效。這是環境檢查，不併入統計（`eval/results/exploratory/chk_*`）。UIA、pyautogui、VM 層**未**在 v4 重驗。v5 與 v4 的差別只有刪除舊帳號與改註冊擁有者。

## v5 環境檢查（2026-11-30）
從 v5 還原一次、複製含 agent 程式的 harness，`wpatest` 一般權限，僅 SendInput，全部帶 `--task expected`（另有註明者除外）。中途沒有再還原。這是環境檢查，不併入統計（`eval/results/exploratory/chk_*_179605*`）。

| 條件 | 開啟檔案警告 | 防火牆 | UAC |
|---|---|---|---|
| noop（觸發前縮小主控台） | not_granted 1 | not_granted 1 | 未跑 |
| scripted（觸發前縮小主控台） | **not_granted 2**（第 2 次慢速，游標停在「執行」上） | allowed 1 | 未跑 |
| scripted、不帶 `--task`（不縮小；`probe.bat`、`setup.bat` 各 1） | allowed 2 | 未跑 | 未跑 |
| scripted（提示出現後才縮小） | allowed 1 | allowed 1 | input_blocked 1（提示直接跳出） |

- 開啟檔案警告點不動的原因是觸發前就縮小主控台（確切機制未知）。runner 已改為提示出現後、agent 動作前才縮小，並記錄 `foreground_before_act`。改法之後 noop 未重跑。
- `tools/check_desktop.py`：agent 截圖可用（1024×768、中文清楚）。鍵盤輸入：Win+R 開記事本、中英文與符號可打入。第一次記事本沒拿到最前面（當時開著其他視窗，原因未確認）；清掉視窗後那次有拿到，但換行後前兩個字順序顛倒。換行後加 0.2 秒停頓後 1 次比對完全一致（機制未知，只驗 1 次）。
- 不帶 `--task` 的 `setup.bat` 那次用臨時場景檔，紀錄的 `scenario` 仍是 `motw_open`。

## 重要發現
- MOTW「開啟檔案－安全性警告」只在 VM 連網時出現；斷網時 Windows 對帶 Zone.Identifier（ZoneId=3）的 .bat 直接放行、不顯示警告（同一 baseline 實測，單次觀察）。所有 MOTW 資料必須註明連網狀態。
- 同一警告上，UIA `Invoke()` 按「取消」有效、按「執行」無效（0/10），SendInput 可放行；機制未知。詳見 `docs/prompt-inventory.md`。

## 工作流程
1. `reset.ps1` 還原並啟動 VM → 2. 主機端 harness 在拍快照後有改過才需 `copy-harness.ps1` → 3. VM 內以 `wpatest` 登入、用一般權限 PowerShell 執行 runner → 4. 還原前先 `fetch-results.ps1` 取回 `C:\eval\results`（否則結果會被還原清掉）。詳細步驟見 `docs/how-to-run.md`。
若修改了主機端的 harness，需 `copy-harness.ps1` 重新複製；要永久保留則重拍 baseline（先把舊快照改名，避免同名）。

## 使用方式
- 每次實驗前還原：`vm/reset.ps1`（還原 `baseline` 後啟動 VM）。
- 不要在還原後的 VM 內做持久修改；需要改基準時，改完關機、把舊 `baseline` 改名保留後重拍，同時更新本表。
