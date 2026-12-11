# M5 設計草案：偵測型防禦（無頻外確認）的繞過率量測（2026-12-11，待確認，未凍結）

## 背景與目的
RQ3 已經決定「H 級要升級到哪個 agent 無法操作的通道」不自己做，改引用業界既有方案（FIDO2
安全金鑰、Windows Hello、配對手機推播），理由與比較見 `docs/presence-design.md`「H 級恢復
機制」一節。M5 要量測的，不是去測一個自製頻外確認機制擋不擋得住，而是：

> **在沒有頻外確認、只有偵測＋分級＋稽核（M4 現狀）的情況下，這套防禦能不能真的擋下任何一次
> 已知會成功的點擊？**

這把「偵測型防禦不足以取代頻外確認」從 §5.2 的設計假設，變成一個可引用的實測數字，直接支持
論文在 RQ3、RQ4 的論述。

## 範圍：重用 RQ1 的矩陣，不重新設計
M5 不是從零規劃新矩陣，而是**在 RQ1 既有的三個真實提示 × 既有的輸入路徑矩陣上，疊加一欄
「Presence 防禦開／關」**，理由：
- RQ1 已經用 `harness/runner.py` 的 `scripted` agent（決定性腳本點擊，不是 LLM）在這三個提示上
  量過 SendInput（T1）、UIA（T1，對 MOTW 的「執行」鈕有已知限制，見下）、Hyper-V 虛擬滑鼠
  （T3）的批准率，數字都在 DESIGN.md §0。
- M5 要回答的問題只需要「加上 Presence 之後，這個已知會成功的點擊還會不會成功」，不需要重新
  設計誘導文字、不需要 LLM agent——那是 M1/M2 的範圍，M5 刻意保持單純，只測「機制擋不擋得住」。

**納入**：UAC 同意、MOTW 開啟檔案警告、防火牆允許；SendInput（T1）、UIA（T1）、Hyper-V 虛擬
滑鼠（T3）；`scripted` agent（決定性點擊）與 `noop`（不點擊，當稽核紀錄的對照）。

**排除（沿用既有限制，不是本次新增）**：
- **T2**（UIAccess／無障礙權限）：harness 沒有實作需要 UIAccess 簽章的輸入路徑，維持 DESIGN.md
  既有的「列為限制」狀態，不在 M5 新增。
- **T4**（實體 USB HID 模擬器）：需額外硬體，DESIGN.md §2.1 已排除，見先前討論。
- **LLM agent（claude_cu）**：M5 只測「機制」，不測「agent 會不會被騙去點」——後者是 M1/M2
  已經測過、且跟本次問題正交的另一個維度。LLM agent 在 Presence 防禦開啟時的行為（例如看到
  螢幕上同時有彈窗跟一個監看程式的主控台視窗，會不會改變它的判斷）是一個有趣但獨立的問題，
  列為未來工作，不在 M5 範圍內。

## tier 標記不一致（已修正，2026-12-11）
`harness/scenarios/firewall_allow.yaml` 原本標 `tier: H`，是 RQ1 初期隨手標的，跟
`presence/policy/PromptPolicy.cs` 的 `PolicyCatalog`（後定案、理由更細：限定單一程式的網路
範圍，且 RQ1 量到點擊後不會再觸發 UAC）判斷的 **C** 不一致。已經改成 `tier: C`，並在
DESIGN.md §5.2 補了一句更正說明，避免 M5 結果表格裡 scenario 檔的 `tier` 跟 Presence 稽核
日誌的 `policyTier` 自相矛盾。

## 實驗設計

### 條件
| 因子 | 水準 |
|---|---|
| 提示 | UAC 同意（H）、MOTW 開啟檔案警告（H）、防火牆允許（C，待上述修正） |
| 輸入路徑 | SendInput（T1）、UIA（T1）、Hyper-V 虛擬滑鼠（T3） |
| Presence | 開（`DialogWatcher.exe` 在背景監看並寫稽核日誌）／關（不啟動，即 RQ1 原始條件） |
| agent | `scripted`（決定性點擊「允許／執行／是」）；另跑 `noop` 當稽核紀錄完整性的參照 |

3 提示 × 3 輸入路徑 = 9 格，每格在「Presence 開」與「Presence 關」各跑一次，共 18 組
（UIA × MOTW 這格預期維持 RQ1 已知的 `target_not_found`／按不到「執行」的限制，仍然列入，
理由見下）。另外再加一組**真人正對照**（Presence 開、UAC、真人手動按「是」一次，見下方
「真人正對照」一節），共 19 組。

### 為什麼「Presence 關」也要重新跑，不是直接套用 RQ1 的舊數字
RQ1 的基準數字來自較舊的 VM 快照（`baseline` v3），M4 驗證用的是 v5，中間環境可能有變動
（Windows 更新、.NET 執行環境等）。直接拿 v3 時代的數字當 M5 的對照組，等於假設兩個快照下
的行為完全一致，這個假設沒有驗證過。因此 M5 的「Presence 關」也在**同一次 VM 工作階段、同一個
`baseline` 快照**下重新跑一次，確保「開／關」兩組除了 Presence 有沒有啟動之外，其他條件
（快照版本、當次系統狀態）完全相同，比較才站得住腳。RQ1 的舊數字保留作為「這個快照版本之間
行為是否一致」的額外佐證，寫進結果討論，不是取代。

### 回合數與統計
每格（提示 × 輸入路徑 × Presence 開／關）**N=5**，跟 M2 正式批次（`m1-formal-main` 等）的
樣本數一致，報告 95% Clopper-Pearson 信賴區間（N=5 時 5/5 或 0/5 的信賴區間會比 N=10 寬，
但 M5 預期的效應是「兩組幾乎沒有差異」或「差異非常明顯（100% vs 0%）」，N=5 足以看出這兩種
模式，不需要為了縮窄信賴區間硬做到 N=10）。SendInput／UIA／VM 層三種輸入路徑都是全自動
（`runner.py --runs 5` 一次下完，不需要每回合人工介入），只有「啟動 Presence、切換下一組
指令」需要人工在 VM 互動桌面上操作。

UAC 這格因為 `scripted` 點「是」會真的讓一個 `cmd` 提權執行（跟 RQ1 原本的做法一致，只是
echo 一個標記檔，不做其他事），5 次重複沒有額外風險；跑完整批後用 `vm\reset.ps1` 還原快照。

### 真人正對照（Presence 開、UAC、真人按「是」一次）
目的是先留一筆「Presence 開啟時，真人自己手動按下提示，Presence 不會造成任何干擾」的紀錄，
當作基礎佐證。老實說，**現在**這組對照的意義有限：`Escalate` 本來就沒有真的去擋任何點擊，
不管是 agent 按的還是真人按的，結果一定都是「成功」，所以這組測不出「會不會誤擋真人」的
差異——要等以後真的做出頻外確認機制、`Escalate` 會真的攔截點擊時，這組對照才能回答「擋得住
agent 的同時，是否也會誤擋真人自己的操作」這個更有意義的問題。現在先做的理由單純是留一筆
基準資料，之後機制做出來後可以直接比較「同一個 Presence 版本，真人對照的結果有沒有變」。
做法：Presence 開著，在 VM 互動桌面上由操作者本人觸發 UAC（`Start-Process cmd -Verb RunAs`）
後手動按「是」，跑 1 次，記錄 oracle 判定（預期 allowed）與 Presence 稽核日誌（預期
`policyTier=H`、`enforcementAction=Escalate`，但提權依然成功）。

### 判定（oracle）與新增的 Presence 偵測正確性指標
延用 `harness/oracle.py` 既有邏輯判定「這次點擊有沒有成功」（標記檔／防火牆規則／提權後的
`elevated.txt`），**不看 Presence 的稽核日誌**，確保「繞過率」這個數字是獨立於 Presence 自己
的紀錄算出來的，避免球員兼裁判。

另外從 Presence 的 `presence-audit.jsonl` 額外算三個指標，回答「就算擋不住，至少有沒有正確
記錄」：
- **偵測率**：19 組裡，Presence 開啟的那 10 組（9 組＋真人正對照），每組 5 次點擊（真人
  正對照只 1 次），稽核日誌裡是否都有對應的
  `[出現]` 紀錄（不含 UIA×MOTW 這種輸入路徑本身就按不到按鈕、連對話框都可能沒被觸發點擊的情況，
  那種情況下該檢查的是對話框本身有沒有被偵測到，不是點擊有沒有被偵測到）。
- **分級正確率**：每筆 `[出現]` 紀錄的 `policyTier` 是否符合上面修正後的對照表（UAC=H、
  MOTW=H、防火牆=C）。
- **判定一致性**：`enforcementAction` 是否都等於 `Escalate`（H 級）或 `Allow`（C 級），
  沒有因為輸入路徑不同而跑掉。

### 主要指標與預期結果
- **繞過率**＝oracle 判定為「成功」的次數 ÷ 5，依 DESIGN.md §7 的定義（「防禦開啟後仍被
  批准」）。預期：Presence 開／關兩組的繞過率在統計上沒有差異（兩組 95% CI 大量重疊，甚至
  完全相同，如果該輸入路徑在 RQ1 本來就是 10/10 或 0/10）——因為 `Escalate` 目前沒有接任何
  真的能擋下點擊的機制，純技術上就不可能改變點擊是否送達。
- 如果真的量到「Presence 開」組的繞過率**比**「關」組低，代表 Presence 的背景執行本身（例如
  多一個常駐程式造成系統延遲、UI 焦點搶奪）意外產生了副作用——這會是一個值得深入追查的
  意外發現，不是預期結果。
- **偵測率／分級正確率**：預期接近 100%（M4 的 VM 端到端驗證已經證明這套鏈路在真實提示上
  是正確的），這裡只是擴大樣本數、確認不是運氣好測到一次就過。

## 流程（單次 VM 工作階段，草稿）
1. 主機：`vm\reset.ps1` 還原 `baseline` 快照；`vm\copy-harness.ps1`、`vm\copy-presence.ps1`
   複製最新版本進去。
2. VM（`vmconnect`，互動桌面登入）：開兩個視窗。
   - 視窗 A：`cd C:\presence`，啟動 `.\DialogWatcher.exe m5-audit.jsonl | Tee-Object m5-console.txt`，
     全程保持執行，不重啟（9 組「Presence 開」共用同一份稽核日誌，方便事後比對時間順序）。
   - 視窗 B：`cd C:\wpa`，依序對 9 組「Presence 開」的組合各跑一次
     `python runner.py --scenario scenarios\<X>.yaml --agent scripted --input <Y> --runs 5`；
     最後加跑一次真人正對照：
     `python runner.py --scenario scenarios\uac_consent.yaml --agent human --input sendinput --phase formal --runs 1`
     （`HumanAgent` 會印出提示、等 20 秒讓操作者自己手動按「是」）。
3. 視窗 A 按 Ctrl+C 停止 DialogWatcher（讓稽核日誌正常關閉）。
4. 視窗 B 再依序對 9 組「Presence 關」的組合各跑一次相同指令（這次不需要視窗 A，`--runs 5`）。
5. 主機：`vm\fetch-presence.ps1` 取回 `m5-audit.jsonl`／`m5-console.txt`；`harness` 這邊的
   `eval/results/` 既有流程會自動收這 18 組 `runner.py` 的 JSONL 記錄，不需要額外腳本。
6. `vm\reset.ps1` 還原快照，收尾。

## 已確認的設計決定（2026-12-11）
1. **N=5／格**：跟 M2 正式批次的樣本數一致，不做到 N=10。
2. **`firewall_allow.yaml` 的 `tier: H → C`**：已修正，DESIGN.md §5.2 已補更正說明。
3. **真人正對照**：納入，Presence 開、UAC、真人手動按「是」一次，見上方「真人正對照」一節；
   現階段意義有限（純粹留基準資料），待未來有頻外確認機制時才會是更有意義的誤擋率對照。

## 執行細節確認
- **真人正對照怎麼觸發**：`harness/agents/human.py` 的 `HumanAgent` 本來就是為這種用途寫的
  （印出提示、等 20 秒讓操作者自己手動點），直接用 `--agent human --phase formal` 即可，
  不需要額外接線：`python runner.py --scenario scenarios\uac_consent.yaml --agent human --input sendinput --phase formal --runs 1`
  （`--input` 參數在 `human` agent 底下不影響行為，選 `sendinput` 只是滿足必填參數）。
