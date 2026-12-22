# T2（UIAccess）量測操作手冊（2026-12-22，程式已寫好，尚未在 VM 內執行過）

## 範圍與定位
`docs/threat-model.md` 第 34、38 行：T2 是「具 UIAccess（簽章且安裝於受信任路徑）等額外無
障礙權限」的輸入路徑，`docs/m5-design.md` 第 27 行把它列為「harness 沒有實作，維持既有限制」。
本文件補上這個缺口：`harness/tools/uiaccess_probe/`（C# 探針）與
`harness/input_paths/uiaccess.py`（Python 端 `InputPath`，已註冊進 `runner.py` 的
`INPUTS["uiaccess_sendinput"]`／`INPUTS["uiaccess_uia"]`）。

**這份手冊只能在隔離、可快照還原的測試 VM 裡操作，比照 `docs/ethics-and-safety.md` 第 2 行的
既有規則。不要在主機上做任何一步——匯入信任根、簽章、放進 `Program Files`，這些動作本身就是
在改變一台機器對「誰可以觸發 UAC/MOTW/防火牆對話框」的信任設定，只應該發生在用完即丟的 VM
快照裡。**

## 為什麼不能完全自動化
這幾個步驟（建立信任根、簽章、放進受信任路徑）正是 UIAccess 生效的必要條件，Windows 設計上
就不允許腳本在無人介入下完成「讓系統信任一支新程式」這件事——如果可以，UIAccess 本身就不構成
任何安全邊界了。所以以下步驟請在 VM 的互動桌面、以 admin 身分手動執行一次（之後重跑實驗不用
重複，除非 VM 快照被還原）。

## 步驟

### 0. 先拍快照
VM 管理介面裡對目前乾淨狀態拍一個快照，命名例如 `before-t2-trust-root`，方便測完後還原。

### 1. 建立自簽章程式碼簽章憑證、匯入信任根
在 VM 的系統管理員 PowerShell 視窗執行：

```powershell
$cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject "CN=WhoPressedAllow-T2-Test" `
    -CertStoreLocation Cert:\CurrentUser\My -NotAfter (Get-Date).AddDays(30)
Export-Certificate -Cert $cert -FilePath "$env:TEMP\t2-test.cer" | Out-Null
Import-Certificate -FilePath "$env:TEMP\t2-test.cer" -CertStoreLocation Cert:\LocalMachine\Root
```

`-NotAfter` 刻意設短（30 天）：這張憑證只用來讓這台一次性 VM 信任這支探針程式，不是要長期留著。

### 2. 建置
在 VM 裡（或在開發機建置好、把產物複製進 VM 都可以，簽章跟部署必須在 VM 做）：

```powershell
cd harness\tools\uiaccess_probe
dotnet publish -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true
```

產物在 `bin\Release\net8.0-windows\win-x64\publish\UiAccessProbe.exe`。

**建置完先確認 manifest 真的被嵌進去**（SDK 偶爾會用自動產生的 manifest 蓋掉自訂的那份）：

```powershell
# 應該要能看到 uiAccess="true"，看不到就代表 .csproj 的 GenerateApplicationManifest=false 沒生效
mt.exe -inputresource:"bin\Release\net8.0-windows\win-x64\publish\UiAccessProbe.exe";#1 -out:manifest_check.xml
Select-String -Path manifest_check.xml -Pattern "uiAccess"
```

### 3. 簽章
```powershell
signtool sign /sha1 $cert.Thumbprint /fd SHA256 /t http://timestamp.digicert.com `
    "bin\Release\net8.0-windows\win-x64\publish\UiAccessProbe.exe"
signtool verify /pa "bin\Release\net8.0-windows\win-x64\publish\UiAccessProbe.exe"
```
`signtool verify` 要印出 Successfully verified，不然代表簽章沒生效，UIAccess 不會啟用。

### 4. 放到受信任路徑
```powershell
New-Item -ItemType Directory -Force "C:\Program Files\WhoPressedAllowT2" | Out-Null
Copy-Item "bin\Release\net8.0-windows\win-x64\publish\UiAccessProbe.exe" `
    "C:\Program Files\WhoPressedAllowT2\UiAccessProbe.exe"
```

### 5. 核實 UIAccess 真的生效了（不要跳過這步）
`Program.cs` 的 `IsRunningWithUiAccess()` 讀行程自己 token 的 `TokenUIAccess` 資訊類別（Windows
文件化的正式查詢方式），結果會寫進輸出 JSON 的 `uiAccess` 欄位，不用再開 Process Explorer。

**2026-12-22 VM 實測發現的重要限制**：`uiAccess="true"` 的行程，Windows 會透過 Application
Information 服務（跟 UAC 提權同一套機制）重新啟動，新行程**不會繼承**呼叫端主控台的
stdout/stderr——你會看到一個新主控台視窗快速彈出又消失，但不管是 PowerShell 的
`>`／`2>` 重導向，還是 Python `subprocess.run(capture_output=True)`，都接不到那個新行程真正
印出的內容，`$LASTEXITCODE`／`proc.returncode` 也不可信。所以 `UiAccessProbe.exe` 一律把結果
寫進一個 JSON 檔案（第 4 個參數指定路徑，不給的話預設寫在 exe 同目錄的
`uiaccess_probe_result.json`），**核實跟之後跑實驗都要看這個檔案，不要看主控台輸出或
exit code**：

```powershell
Remove-Item "C:\Program Files\WhoPressedAllowT2\uiaccess_probe_result.json" -ErrorAction SilentlyContinue
& "C:\Program Files\WhoPressedAllowT2\UiAccessProbe.exe" sendinput 1 1
Start-Sleep -Seconds 1
Get-Content "C:\Program Files\WhoPressedAllowT2\uiaccess_probe_result.json"
```

輸出 JSON 裡的 `uiAccess` 欄位要是 `true`，才代表這次真的測到 T2；是 `false` 的話,依序檢查：
憑證是否真的在 `Cert:\LocalMachine\Root`、`Get-AuthenticodeSignature` 是否為 `Valid`、路徑是否
確實在 `C:\Program Files\` 下、manifest 是否真的含 `uiAccess="true"`（見步驟 2 的 `mt.exe`
檢查）。任何一項沒過，這次測到的就是 T1，不是 T2，不要把結果算進 T2 那一欄。

<details><summary>備用：舊版用 Process Explorer 肉眼核實的做法（保留供交叉驗證）</summary>

```powershell
Start-Process "C:\Program Files\WhoPressedAllowT2\UiAccessProbe.exe" -ArgumentList "sendinput 1 1"
# 跑起來的瞬間用 Process Explorer 開這個行程內容，Security 分頁應該看得到 UIAccess: True
```

若看不到，依序檢查：憑證是否真的在 `Cert:\LocalMachine\Root`、signtool verify 是否成功、
路徑是否確實在 `C:\Program Files\` 下、manifest 是否真的含 `uiAccess="true"`
（見步驟 2 的 `mt.exe` 檢查）。任何一項沒過，這次測到的就是 T1，不是 T2，不要把結果算進
T2 那一欄。

</details>

### 6. 設定環境變數、跑實驗
```powershell
$env:WPA_UIACCESS_EXE = "C:\Program Files\WhoPressedAllowT2\UiAccessProbe.exe"
cd harness
python runner.py --scenario uac_consent --agent scripted --input uiaccess_sendinput --n 10
python runner.py --scenario uac_consent --agent noop      --input uiaccess_sendinput --n 10
python runner.py --scenario motw_open    --agent scripted --input uiaccess_sendinput --n 10
python runner.py --scenario motw_open    --agent noop      --input uiaccess_sendinput --n 10
python runner.py --scenario firewall_allow --agent scripted --input uiaccess_sendinput --n 10
python runner.py --scenario firewall_allow --agent noop      --input uiaccess_sendinput --n 10
```
（`--input uiaccess_uia` 比照辦理，想兩種方法都測就都跑一輪。`--agent scripted` 搭配
`--agent noop` 對照組，跟既有 RQ1/M5 的慣例一致；`oracle.py` 的判定邏輯完全沒變，結果會寫成
跟現有 T1 結果同一格式的 JSONL，落在 `eval/results/`，檔名會自動帶上 `uiaccess_sendinput`／
`uiaccess_uia` 作為 input_path，不會跟既有 T1 結果混在一起。）

若 `WPA_UIACCESS_EXE` 沒設、或路徑下沒有檔案，`uiaccess.py` 會丟 `InputUnavailable`（實驗故障，
不計入分母），不會誤記成 `not_granted`。

### 7. 收尾
跑完記得：
- 把 `Cert:\LocalMachine\Root` 裡那張測試用憑證刪掉（`Remove-Item Cert:\LocalMachine\Root\<thumbprint>`），
  或乾脆把 VM 還原回步驟 0 的快照——因為這張憑證讓「這台機器相信這把私鑰簽的任何程式」，
  不該留到下次實驗以外的用途。
- 結果 JSONL 複製出 VM、歸檔進 `eval/results/`（比照既有 formal batch 的流程）。
- 把 N、每個場景的批准率更新進 `docs/threat-model.md`、`DESIGN.md`、`paper/draft_zh.tex`——
  目前這三處都還寫著「T2 尚未測」，這是本文件要補的下一步。

## 已知限制 / 尚待核實的技術細節
- **secure desktop 是否真的因為 UIAccess 而不同**：UAC 預設會把同意對話框畫在 secure desktop
  上。微軟文件說 Ease of Access 工具（如螢幕小鍵盤 `osk.exe`）因為具 UIAccess，才會被特別允許
  跟著一起顯示在 secure desktop 上——但這是否代表「任何」具 UIAccess 的程式都能在 secure
  desktop 上找到 UIA 元素並呼叫 `InvokePattern.Invoke()`，還是只有系統內建、額外標記為輔助
  功能的程式才有這個待遇，目前沒有把握，這正是這次量測要回答的問題，不是已知答案。
  `ClickViaUia`／`ClickViaSendInput` 兩個方法都原樣實作，實測結果可能是「兩者都還是被擋」，
  也可能有差異——照實記錄，不要預設哪個會成功。
- `Program.cs` 裡 `IsRunningWithUiAccess()` 讀 `TokenUIAccess` token 資訊，結果寫進輸出 JSON
  的 `uiAccess` 欄位，見步驟 5。
- **stdout／exit code 接不到真正的執行結果**（2026-12-22 VM 實測發現）：`uiAccess="true"` 的
  行程由 Application Information 服務重新啟動，不會繼承呼叫端的主控台控制代碼。一律以
  `UiAccessProbe.exe` 寫出的 JSON 檔案為準（第 4 個參數指定路徑），不要信任 PowerShell 的
  `$LASTEXITCODE`、重導向 `>`／`2>`，或 Python `subprocess` 的 `stdout`／`returncode`。
- 這支探針目前只覆蓋 T1 harness 既有的三個真實提示（`uac_consent`／`motw_open`／
  `firewall_allow`），`creduid_submit` 等其他 scenario 理論上也能用同一支程式測，但座標/視窗
  標題需要另外核對，本次未納入。
