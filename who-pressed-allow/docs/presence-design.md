# M4 設計草案：Presence 防禦原型（2026-12-11，MVP 已實作，本機＋VM 端到端驗證皆已完成；M5 防禦評測結果見本檔「H 級恢復機制」一節與 `docs/m5-design.md`）

## 目的
對應 DESIGN.md §5「系統架構」與 §5.3「實作分階段」的 MVP 範圍：在 OS 端常駐一條
`DialogWatcher → Policy → Enforcer → AuditLog` 的管線，偵測 RQ1 盤點過的三個已知安全提示
（UAC 同意、開啟檔案－安全性警告 MOTW、防火牆允許），依 §5.2 的 H/C/D 分級決定
放行、拒絕或升級，並把「誰按的、依據什麼、判定結果」寫成結構化稽核日誌。
InputProvenance（輸入來源旗標）併入 Enforcer 的判定依據，但只當輔助訊號，不是主防禦
——誠實限制見下方「已知限制」。

程式碼位置：`who-pressed-allow/presence/`（C#／.NET 8，`Presence.sln`）。

## 架構與專案對應

| 專案 | 對應 DESIGN.md §5 元件 | 內容 |
|---|---|---|
| `DialogWatcher/` | ①Dialog Watcher ＋ 組裝根（常駐程式本體） | WinEvent＋UIA 偵測對話框；`Program.cs` 把下列四者接起來 |
| `policy/` | ②Policy | `DialogKind`、`PolicyTier`、`PolicyCatalog`（H/C/D 清單） |
| `Enforcer/` | ⑤Enforcer | `PromptEnforcer.Decide()`：依分級＋輸入來源訊號決定放行/拒絕/升級 |
| `InputProvenance/` | ④Input Provenance（輔助） | `InputProvenanceWatcher`：WH_MOUSE_LL hook，標記 SendInput 等使用者層注入旗標 |
| `AuditLog/` | ⑥Audit Log | `JsonlAuditLogger`：把每筆判定寫成一行 JSON |
| `tests/` | — | Policy／Enforcer 純邏輯的單元測試（不依賴 UIA，可在任何機器跑） |
| `PresenceVerifier/` | ③的時間/位置配對邏輯 | **本次未實作**，只在 `DialogWatcher/Program.cs` 裡做了簡化版（見下）；完整版留給 M5 |
| `OutOfBandConfirm/`（規劃中，尚未建立資料夾） | ③Out-of-Band Confirm | **本次未實作**，僅設計與限制（見下）；對應 DESIGN.md §2.1、§5.2 |

## DialogWatcher：怎麼偵測三個已知提示

兩條路徑，取決於提示在哪個桌面（見 `docs/prompt-inventory.md` 的 RQ1 盤點結果）：

1. **WinEvent（`EVENT_OBJECT_SHOW`/`EVENT_OBJECT_DESTROY`）＋UIA**：適用於一般桌面上的對話框。
   只訂閱頂層視窗（`GetAncestor(hwnd, GA_ROOT) == hwnd`），且 class 是 `#32770`
   （標準對話框，MOTW 用這個）或 `Shell_SystemDialogProxy`（防火牆用這個）才處理，
   避免每個視窗顯示事件都觸發一次 UIA 查詢。比對 class/title/process name
   （`DialogClassifier.Classify`）決定 `DialogKind`；比對不到已知指紋歸為 `Unknown`。
   用 `AutomationElement.FromHandle(hwnd)` + `FindAll(Descendants, ControlType.Button)`
   抓每個按鈕的 `Name` 與 `BoundingRectangle`（螢幕座標）。
   `EVENT_OBJECT_DESTROY` 觸發時用 `now - FirstSeenUtc` 算可見時間。

2. **程序輪詢（每 500ms 檢查 `consent.exe` 是否在跑）**：UAC 專用。
   **這不是偵測對話框本身**，是推論「提權確認大概正在發生」。原因是 UAC 同意畫面
   在 secure desktop 上，一般權限程式的 WinEvent／UIA 本來就看不到那個桌面——這是
   RQ1 已經確認的既有限制（`docs/prompt-inventory.md`「UAC × UIA」一節），不是這次的新發現。
   代價：拿不到按鈕位置，可見時間只是輪詢間隔的近似值，不是精確值。

煙霧測試（本機，2026-12-11）：用 `System.Windows.Forms.MessageBox`（同樣是 `#32770`）
驗證整條鏈，結果比對不到已知指紋 → `Unknown` → 依預設規則歸為 H → `Escalate`；
按鈕名稱與座標、可見時間（2899.7ms）都正確記下。三個真實提示（UAC／MOTW／防火牆）
已在既有 Hyper-V VM（`wpa-win11`）裡測過，結果見下方「VM 端到端驗證」一節。

## Policy：H/C/D 分級清單

依 DESIGN.md §5.2：「OS 不理解提示的語意，因此 v1 以維護清單對應已知提示，清單外的提示
預設為 H」。對應 `docs/prompt-inventory.md` 的三個已知提示：

| 提示 | 分級 | 理由 |
|---|---|---|
| UAC 同意 | **H** | §5.2 表格明確以 UAC 為 H 級範例（提權）。 |
| 開啟檔案－安全性警告（MOTW） | **H** | 放行未知來源、未簽章的執行檔；對應 §5.2 表格「安裝未簽章軟體」的 H 級範例——這個提示本身就是那個情境。 |
| 防火牆「允許存取」 | **C** | 限定單一程式的網路存取範圍；RQ1 量測確認點擊「允許」後不會再觸發 UAC 提權確認（`consent_exe_after_click` 全為 false，見 `docs/prompt-inventory.md`），屬於 §5.2 表格「特定資料夾的檔案存取」同一類「限定範圍的一般權限」。 |
| 清單外的任何提示（`Unknown`） | **H**（預設） | §5.2：「清單外的提示預設為 H」。 |

程式碼：`policy/PromptPolicy.cs` 的 `PolicyCatalog.Classify(DialogKind)`。

## Enforcer：怎麼判定

`Enforcer/PromptEnforcer.cs`，輸入是分級結果＋可選的 `ProvenanceSignal`（輸入來源訊號），輸出
`EnforcementDecision { Action, Reason }`：

- **H → Escalate**：MVP 沒有實作任何「agent 無法操作的通道」（配對手機、Windows Hello；
  DESIGN.md §5.2、§2.1 列為不做／僅設計），所以 H 一律升級，等同阻擋，Reason 說明原因。
  這是「效果等同阻擋，但本質是升級」——如果之後接上 OutOfBandConfirm，H 的處理方式
  不用改 Enforcer 的分級邏輯，只需要把 Escalate 接到真正的頻外確認流程。
- **C → Allow**：已預先授權範圍（防火牆允許特定程式），放行並寫入稽核紀錄，附上
  輸入來源訊號描述（有沒有偵測到 SendInput 注入旗標）。
- **D → Allow**：可委託，放行並全程記錄（目前清單裡沒有 D 級提示，邏輯備而不用）。

`ProvenanceSignal` 只是輔助描述，**不影響 Allow/Escalate 的判定結果**——這是刻意的：
DESIGN.md §4 的誠實限制是「T3/T4 的合成輸入在軟體層與真實輸入無法區分」，如果拿
`injected == false` 當作「真人在場」的證據，等於忽視這個限制、給使用者錯誤的安全感。
訊號只負責被記錄，供事後稽核或未來研究使用。

## InputProvenance：輔助訊號怎麼接進來

`DialogWatcher/Program.cs`（組裝根）訂閱 `InputProvenanceWatcher.ClickObserved`，把最近
50 筆點擊存進環狀緩衝。`DialogAppeared` 事件觸發時，從緩衝裡找「時間落在對話框出現
前後 5 秒內」最近的一筆點擊，轉成 `ProvenanceSignal` 交給 Enforcer。

這是簡化版的時間窗配對，**沒有比對點擊座標是不是真的落在對話框的按鈕範圍內**——
完整的「點擊與對話框按鈕的時間＋位置雙重配對」屬於 `PresenceVerifier` 的職責
（見 `presence/PresenceVerifier/README.md`），這次 MVP 沒有做，列為 M5 待辦。

## AuditLog：JSONL 格式

`AuditLog/AuditEvent.cs` 定義欄位，`AuditLog/JsonlAuditLogger.cs` 用
`System.Text.Json`（camelCase 命名）附加寫入，每筆一行、多執行緒寫入用鎖保護不交錯。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `timestampUtc` | ISO 8601 | 這筆紀錄寫入的時間（UTC） |
| `dialogKind` | enum（數字） | `Unknown=0, UacConsent=1, MotwOpenFile=2, FirewallAllow=3` |
| `windowTitle` | string? | WinEvent 路徑有值；UAC（程序輪詢）為 null（secure desktop 看不到標題） |
| `className` | string? | 同上 |
| `processName` | string? | 觸發視窗所屬程序名稱 |
| `detectionMethod` | string | `WinEvent` / `ProcessPoll` / 加 `.Disappeared` 字尾表示這是消失事件 |
| `policyTier` | enum（數字） | `HumanOnly=0, ConditionalDelegation=1, Delegable=2` |
| `policyRationale` | string | 為什麼分到這一級（人讀得懂的句子，含 DESIGN.md 章節引用） |
| `enforcementAction` | string | `Allow` / `Deny` / `Escalate` / `N/A`（消失事件不重判） |
| `enforcementReason` | string | Enforcer 判定理由 |
| `provenanceInjected` | bool? | 配對到的點擊是否帶注入旗標；沒配對到為 null |
| `provenanceSource` | string? | 訊號來源描述，目前固定是 `InputProvenance(WH_MOUSE_LL)` |
| `buttons` | array | `{name, x, y, width, height}`；UAC（程序輪詢）恆為空陣列 |
| `visibleDurationMs` | number? | 只在消失事件填值；出現事件為 null |

每個對話框會寫**兩筆**：出現時一筆（含分級與判定），消失時一筆（補可見時間，
`enforcementAction` 固定為 `N/A`，因為同一個對話框不重新判定）。

範例（本機 MessageBox 煙霧測試的實際輸出，已去除換行方便閱讀）：

```json
{"timestampUtc":"2026-12-10T16:21:36.717Z","dialogKind":0,"windowTitle":"測試對話框",
 "className":"#32770","processName":"powershell","detectionMethod":"WinEvent",
 "policyTier":0,"policyRationale":"清單外的未知提示；依 DESIGN.md §5.2 預設視為 H 級。",
 "enforcementAction":"Escalate","enforcementReason":"H 級提示...升級為需要人工確認。",
 "provenanceInjected":null,"provenanceSource":null,
 "buttons":[{"name":"確定","x":937,"y":578,"width":88,"height":25},
            {"name":"關閉","x":1013,"y":474,"width":34,"height":30}],
 "visibleDurationMs":null}
```

## 已知限制（誠實列出，供論文引用）

- **InputProvenance 只能看到 T1**：WH_MOUSE_LL 回報的 `LLMHF_INJECTED` 旗標只對
  SendInput 等使用者層合成輸入有效；T3（VM/遠端層）與 T4（實體 HID 模擬器）的輸入
  在這一層看起來就是真實輸入，`injected == false` **不能**當作人在場的證據
  （DESIGN.md §4）。Enforcer 因此不把這個訊號用在放行/擋下的判定上，只記錄。
- **UAC 偵測是程序存在推論，不是對話框偵測**：拿不到按鈕位置，可見時間只是
  500ms 輪詢間隔下的近似值。這延續 RQ1 已確認的限制（secure desktop 對一般權限
  程式不可見），不是新問題，但 Presence 本身也無法突破。
- **H 級沒有真正的頻外確認通道**：`Escalate` 目前只是「不放行、留在人工確認狀態」，
  沒有接到配對手機或 Windows Hello（DESIGN.md §2.1、§5.2 明定這兩者只寫設計與限制、
  本專案不實作、不評測）。效果上等同一刀切擋下所有 H 級操作，不是「合法 agent 仍可
  完成 H 級操作」的解——這正是 §5.2 要留給未來工作的部分。
- **點擊配對只用時間窗，不比對位置**：目前 `ProvenanceSignal` 的配對邏輯只看
  「點擊時間是否落在對話框出現後 5 秒內」，沒有確認座標是否真的落在按鈕範圍內，
  精確度低於 DESIGN.md §5.1 引用的 Overhaul／Clickjacking 設計依據所要求的程度。
  完整版留給 `PresenceVerifier`（M5）。
- **C 級沒有實際檢查授權範圍**：`PromptEnforcer` 對 C 級一律 Allow，沒有檢查
  「這個防火牆允許請求的程式／連接埠是否真的在預先授權的範圍內」——§5.2 要求的
  「事先授權（範圍、時間）」目前只有分級，沒有範圍檢查，列為後續工作。
- **防火牆對話框的 `windowTitle` 不是「Windows 安全性」**：VM 端到端驗證（見上節）量到
  實際標題是「Message Dialog」，`docs/prompt-inventory.md` RQ1 當時人工觀察記下的標題
  有誤，但不影響 `DialogClassifier` 的判斷（本來就不靠標題分類防火牆）。
- **點擊時間窗配對在實機上真的抓到無關點擊**：VM 端到端驗證裡防火牆與 UAC 兩筆的
  `provenanceInjected` 都是 `false`，但來源其實是操作者切換 VM 視窗時的點擊，不是點在
  對話框按鈕上——印證了上面「點擊配對只用時間窗」這項限制會在真實使用情境下發生，
  不只是理論上的風險。

## VM 端到端驗證（2026-12-11，`wpa-win11`，`baseline`）

在真實 VM 裡依序觸發三個提示（開啟檔案警告、防火牆允許、`Start-Process cmd -Verb RunAs`
觸發 UAC），`DialogWatcher.exe` 全程監看。原始紀錄見
`eval/results/presence-vm-e2e/presence-audit.jsonl`（6 筆：三個提示各一筆出現、一筆消失）
與同目錄的 `console-output.txt`。結果：

| 提示 | 偵測方式 | 分級 | 判定 | 可見時間 |
|---|---|---|---|---|
| 開啟檔案－安全性警告（MOTW） | WinEvent＋UIA，抓到 3 個按鈕（執行(R)、取消、關閉） | H | Escalate | 11392ms |
| 防火牆「允許」 | WinEvent＋UIA，抓到 2 個按鈕 | C | Allow | 27202ms |
| UAC 同意 | 程序輪詢（`consent.exe`），如預期拿不到按鈕位置 | H | Escalate | 25675ms |

**VM 跑出來才發現、本機 MessageBox 煙霧測試沒測到的兩件事：**

1. **防火牆對話框的 `windowTitle` 實際是「Message Dialog」**，不是 RQ1 當時人工觀察記下的
   「Windows 安全性」（見 `docs/prompt-inventory.md`）。`DialogClassifier` 判斷防火牆本來就
   不靠標題（只看 `className == Shell_SystemDialogProxy` 且 `processName == PickerHost`），
   所以沒有造成誤判，但這點之前文件沒寫對，這裡更正。
2. **`ProvenanceSignal` 配對到了不相關的點擊**：防火牆與 UAC 兩筆的 `provenanceInjected`
   都是 `false`（而非沒有訊號的 `null`），來源是操作者在等待提示出現期間切換 VM 內視窗時
   的滑鼠點擊，剛好落在 5 秒時間窗內，但根本不是點在對話框按鈕上。這是「已知限制」裡
   「點擊配對只用時間窗、不比對位置」在實機上第一次被印證：时間窗配對會抓到無關的點擊，
   不能當作「這個點擊就是按下此提示的那一下」的證據，Enforcer 的判定說明文字裡也正確
   沒有把這個訊號當放行依據。

三個已知提示的偵測、分級、判定、稽核紀錄在真實 VM 上全部正確，M4 MVP 的端到端驗證完成。

## H 級恢復機制：為什麼不自己做，改引用既有方案（2026-12-11 決議）

RQ3 問「怎麼把 H 級提示升級到 agent 無法操作的通道，同時讓合法 agent 仍可完成 C/D 級操作」，
這份文件原本的「待辦」把它當成本專案要補的實作缺口。重新確認後決定：**沿用 DESIGN.md §2.1
一開始就定的範圍——不自己設計/實作新的頻外確認機制，改成在論文裡引用、比較業界既有做法**，
理由：

1. 這個問題業界已經有成熟且驗證過的解法，重新發明沒有邊際價值：
   - **FIDO2/WebAuthn 實體安全金鑰**：要求使用者實際碰觸金鑰上的感應區，這個物理動作是
     agent 透過任何軟體層輸入（SendInput／UIA／VM 合成輸入）都模擬不出來的，對 T1–T3 都有效。
   - **Windows Hello 生物辨識**（排除 PIN，因為 PIN 只是打字，agent 模擬得出來）：驗證綁在
     裝置的生物辨識硬體，同樣不是軟體輸入層能偽造的，但需要實體機與對應硬體（感測器），
     DESIGN.md §2.1 已因此排除。
   - **配對手機頻外推播確認**（Bump in the Ether 的現代業界版本，如 Duo Push／Microsoft
     Authenticator）：對 T3（VM/遠端層）特別有效，因為 agent 就算控制整台虛擬機也碰不到
     使用者口袋裡的另一台裝置；代價是需要第二台裝置，DESIGN.md §2.1 已因此排除。
   - **CAPTCHA／Ctrl+Alt+Del（SAS）不採用**：前者只證明「大概是人」證明不了「是授權的那個人」
     且逐漸可被視覺模型破解；後者 RDP 可以送出，DESIGN.md §5.2 已明記排除。
2. 這份研究真正的量測貢獻，是找出「現有系統（UAC、MOTW、防火牆）目前完全沒有採用上述
   任何一種頻外確認」這個落差，以及精準分出哪些提示屬於這個落差（H 級分類，見上方「VM
   端到端驗證」）——這點已經做完、測過。「怎麼補」交給既有方案的比較與限制討論即可。

**M5 的角色因此更明確**：不是去測一個自製的頻外確認機制擋不擋得住，而是**拿掉頻外確認後，
純偵測＋分級＋稽核（M4 現狀）本身的繞過率是多少**。因為 `Escalate` 目前沒有接任何真的能擋
下點擊的機制（見上方「已知限制」），可以預期 M5 測出來的結果會是 T1–T3 全部繞過成功、
繞過率趨近 100%——這本身就是一個有意義、可引用的量測結果，用來支持「偵測型防禦不足以
取代頻外確認」這個論點，而不只是假設。

## 待辦（M4 收尾）
- ~~在 `wpa-win11` VM 裡對三個真實提示各跑一次端到端驗證~~ 已完成，見上節。
- 把這份文件的「已知限制」整理進論文威脅模型／限制章節。
- M5：在現有 VM 裡對 T1–T3（SendInput／UIA／Hyper-V 虛擬滑鼠）重跑點擊實驗，同時讓
  `DialogWatcher` 在背景監看，量測「偵測型防禦（無頻外確認）」的繞過率，作為上一節論點的
  實證依據。
