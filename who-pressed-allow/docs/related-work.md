# 相關工作與差異

整理日期：2026-11-25。來源：儲存庫根目錄下 `論文/` 資料夾的 18 篇 PDF（含 2026-11-25 新增的 arXiv 2604.18860）。
待辦：AgentSentinel、MirrorGuard 的 venue 未確認；Survey 以 USENIX 版（SoK）為準；Overhaul 為 DSN'16、Not-a-Bot 為 NSDI'09、A11y Attacks 為 CCS'14、User-Driven Access Control 為 S&P'12、TapTrap 為 USENIX Security'25。

## 閱讀深度（誠實紀錄）
- **逐段讀（摘要、引言、威脅模型、相關工作、討論）**：A11y Attacks、Overhaul、Not-a-Bot、User-Driven Access Control、CSAgent、The Agent Clicks Approve、Allow to Achieve、Mind the Gap、Temporal UI State Inconsistency（2604.18860，另讀了攻擊與防禦設計）。
- **讀摘要與引言，加全文關鍵字搜尋**（UAC、secure desktop、SendInput、防火牆、MOTW、對話框、provenance、attest）：Systematization（Microsoft）、AgentSentinel、MirrorGuard、Invisible Ink、Clickjacking、Cloak and Dagger、TapTrap、Towards Automating Data Access Permissions、Attack and Defense Landscape（Survey）。
- 因此下表「無／未見」的意思是「在上述閱讀範圍內沒看到」，**不是**證明文獻上不存在。寫論文前，後兩類需要補讀實驗與討論章節。

## 一、最接近的工作（需正面區分）

### 1. Temporal UI State Inconsistency（arXiv 2604.18860，UCSD，2026-04）
- 做什麼：在 Ubuntu/X11 上形式化「桌面 TOCTOU」（觀察到動作之間平均 6.51 s）；三種攻擊（通知覆蓋、視窗焦點操縱、網頁 DOM 注入），視窗焦點操縱對 Claude Opus 4.6 等三個模型 100% 重導動作；提出 PUSV：動作送出前重新驗證 UI 狀態（像素 SSIM、截圖差異、視窗清單差異），對 OS 層攻擊 100% 攔截，對 DOM 注入 0%。
- 與我們的差異：
  - 它問的是「agent 看到的畫面在點擊前被換掉」；我們問的是「系統提示的『允許』能不能被非人輸入批准」。威脅不同：它是攻擊者**騙 agent 點錯地方**，我們是 **agent（或任何程式）自己點得到並批准**，不需要攻擊者介入畫面。
  - 平台是 Ubuntu；我們是 Windows 真實的系統提示（UAC、防火牆、開啟檔案警告）。
  - 防線在 agent 端（動作送出前驗證），依賴 agent 中介層配合；我們的防線放在作業系統側，不依賴 agent。
  - 它的 zenity 對話框攻擊是自製對話框，**不是**真實系統安全提示；沒有量測真實提示。
- 互補關係：它的攻擊會讓 agent 點到攻擊者視窗；我們的結果說明即使點對了，批准一個安全決策也沒有「人在場」檢查。可以引用它作為「桌面 agent 的 UI 層風險」的背景。
- 它自己的文獻定位：稱自己是桌面 TOCTOU 的「第一個系統化形式化」，並引用 Microsoft SoK（Jones et al.）。Mind the Gap 也指出 Jones et al. 已提過桌面 CUA 的 TOCTOU 風險。因此我們不要重複主張 TOCTOU 的新穎性。

### 2. A11y Attacks（CCS'14，Georgia Tech）
- 做什麼：評估 Windows 8.1、Ubuntu、iOS、Android 的無障礙介面，找出 12 種繞過 UAC、沙盒等防禦的攻擊。
- **重要事實**：論文明講，惡意程式用合成點擊**無法**騙過 UAC，因為 UIPI 阻止低完整性層級程式對較高層級視窗送輸入，UAC 視窗在 System 層級；他們是改走 Explorer 白名單、無障礙服務等其他途徑繞過。
- 與我們的關係：我們 UAC 被擋（SendInput 0/3 事件送出）**與其一致**，只算「在 Windows 11 重現」，**不是新發現**。
- 差異：它的主角是惡意程式與無障礙 API，沒有 AI agent；沒有測防火牆、開啟檔案警告等一般桌面提示；沒有輸入路徑對照與統計。

### 3. 「人在場」防禦的前人（防禦思路不是首創）
| 論文 | 機制 | 侷限（相對我們的場景） |
|---|---|---|
| Overhaul（DSN'16） | 存取麥克風、相機、剪貼簿、螢幕內容前，檢查是否剛有實體輸入裝置的操作（時間相近），並有視覺提示；原型在 Linux/X11 | 保護對象是隱私資源，不是安全決策提示；沒有 AI agent；Linux |
| Not-a-Bot（NSDI'09） | 在 hypervisor 中放證明程式，請求若在實體鍵鼠操作後短時間內送出就加上簽章證明，伺服器端驗證 | 目標是垃圾郵件、DDoS、點擊詐欺；證明對象是遠端伺服器，不是本機提示 |
| User-Driven Access Control（S&P'12） | 存取控制小工具（ACG）：使用者對不可偽造的 UI 元件的真實操作，等同授權 | 需要應用程式改寫；新作業系統設計，不是改造 Windows |
結論：**「用實體輸入作為人在場證明」這個思路已存在**。我們的貢獻要放在：Windows 桌面系統提示、AI agent 的威脅場景、逐提示的實測與分級委託，而不是首創此機制。

## 二、agent 端的安全研究（問題不同）
| 論文 | 平台 | 研究什麼 | 與我們的差異 |
|---|---|---|---|
| Allow to Achieve（arXiv 2608.04755） | Android（注入權限彈窗） | 4 個 MLLM 在任務驅動下過度授權；agent 的「權限判斷力」；任務脈絡與請求者身分會改變授權率（例如 26/32 變 0/32） | 研究 agent 的**判斷**，且彈窗是注入的 Android 風格；我們研究**輸入是否被系統接受**，且是真實 Windows 提示 |
| The Agent Clicks Approve（arXiv 2610.15138） | 瀏覽器 | 頁面注入文字使 agent 按下 OAuth 同意按鈕（73/73 成功）；防禦放在伺服器端，比對任務範圍 | 網頁授權，非 OS 提示；confused deputy 問題；防禦在服務端 |
| Invisible Ink（arXiv 2608.02018） | VM 與網頁 | 低危害注入任務能繞過 agent 防禦與（模擬的）人工確認 | 在檢驗「人確認」是否有效；我們檢驗「系統能否分辨是不是人」 |
| Systematization of CUA（Microsoft，arXiv 2507.05445） | 桌面與瀏覽器 | 七類 CUA 風險；點出「缺少輸入來源追蹤」「人在迴路確認脆弱」 | 概念與案例，沒有對 Windows 各提示做量測；可作為我們動機的引用 |
| CSAgent（arXiv 2509.22256） | Android 等 | 靜態、意圖與情境感知的存取控制政策，作業系統服務強制執行 | 政策依賴 agent 的意圖與情境；我們不信任 agent，防線在輸入來源 |
| AgentSentinel、MirrorGuard | 桌面（Ubuntu/OSWorld 類） | agent 端即時稽核、動作修正 | 防在 agent 決策上，agent 被繞過或不配合就失效 |
| Mind the Gap（arXiv 2601.12349） | Android | Action Rebinding（觀察與動作之間的缺口被惡意 App 利用） | 與 2604.18860 同屬 TOCTOU 系列；另提到可由「合成輸入過於規律」偵測 agent，這支持我們「輸入來源可被辨識」的想法，但那是行為特徵，非密碼學證明 |
| Towards Automating Data Access Permissions | 資料存取 | 預測使用者的權限決定，以自動代為授權 | 方向相反：它要自動代按，我們要分辨哪些**不該**代按 |

## 三、UI 欺騙類（威脅是騙點，不是誰在點）
Clickjacking（Huang et al.）、Cloak and Dagger（Android，SYSTEM_ALERT_WINDOW 與無障礙服務）、TapTrap（Android 動畫，USENIX Sec'25）。攻擊是讓使用者或 agent「看錯」而點到不該點的；防禦（如 InContext）偏向確保「點擊在正確的上下文」。與我們的問題（誰在點）正交；Cloak and Dagger 另示範可注入假輸入，可作為「合成輸入威脅」的引用。

## 四、我們目前站得住的差異（寫報告用）
1. **量測**：在真實 Windows 11 上逐一量測 UAC、開啟檔案警告、防火牆「允許」；結果只有 UAC 受 secure desktop 保護，另外兩個可被使用者層輸入批准，且防火牆點擊後沒有再要求 UAC。在已讀範圍內沒有看到對這兩個提示的實測。
2. **方法**：以系統狀態判定（規則是否建立、程式是否執行），附負對照與 Clopper-Pearson 信賴區間，並公開作廢資料的處理。
3. **定位**：把「人在場」放進 AI agent 的脈絡，並依提示重要性分級決定可否委託；防線在 OS 側，不依賴 agent。

## 五、不能主張的說法
- 不能說「UAC 擋合成輸入」是新發現（A11y 已寫）。
- 不能說「用實體輸入證明人在場」是首創（Overhaul、Not-a-Bot、ACG）。
- 不能說「桌面 TOCTOU」是我們的貢獻（2604.18860、Microsoft SoK）。
- 不能用「首創」「沒人做過」等絕對說法；只能寫「在我們調查的文獻中，未見對 Windows 系統提示的實測」。
