# 相關工作與差異

整理日期：2026-11-25。來源：儲存庫根目錄下 `論文/` 資料夾的 18 篇 PDF（含 2026-11-25 新增的 arXiv 2604.18860）。
Overhaul 為 DSN'16、Not-a-Bot 為 NSDI'09、A11y Attacks 為 CCS'14、User-Driven Access Control 為 S&P'12、TapTrap 為 USENIX Security'25。

**2026-12-18 查證結果（為了找「近兩年頂會、主題相關、能講出我們贏在哪」的論文做的一輪網路搜尋，詳見下方 AgentSentinel 小節）：**
- **AgentSentinel 的 venue 已確認**：ACM CCS 2025（*Proceedings of the 2025 ACM SIGSAC Conference on Computer and Communications Security*，DOI `10.1145/3719027.3765064`，2025-11-19 出版，頁 3535–3549）。PDF 已存於 `論文/` 資料夾，2026-12-18 已讀全文確認機制細節。
- **MirrorGuard 的「CCS 2026」說法不可採信**：查了它的 arXiv 預印本（2601.12822），PDF 用的是 CCS 的 LaTeX 範本格式，但 `\acmConference` 的 booktitle 欄位仍是範本佔位字樣「Proceedings of the ACM Conference (XXX)」、DOI 也是模板值 `nnnnnnn.nnnnnnn`——這是作者自己還沒填上真正的接受資訊，不是已經被接受。某個 GitHub 整理清單把這個誤判成「CCS'26」，不可採信。
- **Mind the Gap 的「CCS 2026」說法同樣不可採信**：同一個 GitHub 清單的誤判，查證後只找到 arXiv 預印本（2601.12349，曾用標題「Zero-Permission Manipulation」），沒有任何官方 venue 紀錄。
- **「CaMeLs Can Use Computers Too」不是 NDSS**：先前一次搜尋結果誤把它標成 NDSS 2025，查證後它其實是 NeurIPS/ICML 2026（機器學習頂會，非資安頂會），而且主題是用「規劃先於看畫面」的控制流完整性防 prompt injection，跟我們研究的「輸入來源是不是人」是不同問題，不列入比較。
- 其餘跟我們主題最相關的幾篇（VAV/`toctouDesktop`、Allow to Achieve、The Agent Clicks Approve、Invisible Ink、Microsoft SoK、CSAgent、I-HITL、Consent Integrity）目前查證全部仍只是 arXiv 預印本，沒有同儕審查 venue。MOTW／secure desktop／UAC 繞過這個主題本身，查無任何近兩年（2024–2026）USENIX Security／CCS／S\&P／NDSS 論文，唯一相關的是 2014 年一場 Black Hat 議程（非同儕審查）。

## 閱讀深度（誠實紀錄）
- **逐段讀（摘要、引言、威脅模型、相關工作、討論）**：A11y Attacks、Overhaul、Not-a-Bot、User-Driven Access Control、CSAgent、The Agent Clicks Approve、Allow to Achieve、Mind the Gap、Temporal UI State Inconsistency（2604.18860，另讀了攻擊與防禦設計）。
- **讀摘要與引言，加全文關鍵字搜尋**（UAC、secure desktop、SendInput、防火牆、MOTW、對話框、provenance、attest）：Systematization（Microsoft）、AgentSentinel、MirrorGuard、Invisible Ink、Clickjacking、Cloak and Dagger、TapTrap、Towards Automating Data Access Permissions、Attack and Defense Landscape（Survey）。
- 因此下表「無／未見」的意思是「在上述閱讀範圍內沒看到」，**不是**證明文獻上不存在。寫論文前，後兩類需要補讀實驗與討論章節。

## 一、最接近的工作（需正面區分）

### 1. Temporal UI State Inconsistency（arXiv 2604.18860，UCSD，2026-04，2026-12-11 補讀全文確認細節）
- 作者：Wenpeng Xu（UCSD，單人），code/data 公開於 github.com/OwenXu6/gui_agent。無同儕審查 venue 資訊，僅 arXiv。
- 形式化：定義 Visual Atomicity Violation（VAV）——agent 在 T_obs 截圖判斷要點座標 c，到 T_act 實際送出點擊之間（Δ=T_act−T_obs），若 c 位置的畫面元素已換成攻擊者控制的元素，就是一次 VAV；實測 OSWorld/Ubuntu 22.04 上觀察-動作缺口平均 6.51 秒（σ 3.59，n=10 任務，Claude Opus 4.6 agent，pyautogui 送出輸入）。
- 三種攻擊原型，皆為**攻擊者自製的覆蓋層**（Tkinter／zenity／網頁 DOM），不是真實系統安全提示：
  - A 通知覆蓋（corner_banner／zenity_dialog／全螢幕）：僅全螢幕對 Claude 有效（66.7%），corner/zenity 幾乎 0%，三格任務合計 22.2%（30/135）。
  - B 視窗焦點操縱（誘餌視窗先隱藏，1 秒後浮現到目標點擊座標上）：對 Claude/GPT-4o/Qwen3.6-plus 分別 100%／57.8%／0% 成功重導點擊（論文歸因於座標校準差異）。
  - C 網頁 DOM 注入（透明覆蓋攔截點擊改送往攻擊者端點）：三個模型皆約 91–100% 成功，且畫面像素在 T_obs/T_act 之間完全沒有視覺變化。
- 防禦 PUSV（送出點擊前，於 T_act−ε 再截一張圖重新核對：L1 點擊處 160×160 像素 SSIM、L2a 全域灰階差異、L2b 視窗清單差異）：對 A、B（有視覺/視窗層變化）接近 100% 攔截（跨三模型 A 99.3–100%、B 皆 100%）；對 C（DOM 層注入、像素不變）幾乎 0% 攔截（SSIM≈1.0，誤報率 0）。
- 與我們的差異：
  - 它的三個攻擊全部是**攻擊者刻意偽造、用來騙 agent 點錯位置**的覆蓋層；論文本身承認沒有測真實系統安全提示。我們的威脅模型相反：**不需要攻擊者偽造任何畫面**——問題是 Windows 真實的 UAC／MOTW／防火牆提示本身，能不能直接被非人輸入（agent 自己、或任何程式送出的合成輸入）批准，不涉及畫面被換掉。
  - 防線位置不同：它的 PUSV 裝在 agent 的執行迴圈裡（動作送出前重新驗證畫面），依賴 agent 中介層配合，agent 若不配合就無效；我們的防線（Presence/DialogWatcher）裝在作業系統側，不管 agent 願不願意配合都會記錄/判定。
  - 平台：它是 Ubuntu/GNOME＋OSWorld；我們是 Windows 11 真實系統提示。
  - 可互相佐證的一點：PUSV 對「畫面沒有視覺變化的繞過」（C，DOM 注入）幾乎失效——這跟我們 M4/M5 的結論同構：**單靠畫面/狀態比對型的偵測防禦，遇到不改變可觀察畫面狀態的繞過方式就會失效**，可在論文討論中互相引用佐證「偵測型防禦有結構性上限」這個論點。
  - 我們的「時間差」子實驗（M2，截圖後、點擊前彈出*真實*系統提示，見 `docs/m2-timing-gap-design.md`）已於 2026-12-12 執行完成，仍站得住、與它互補而非重複：它測的是「攻擊者偽造的假提示能不能騙到點擊」，我們測的是「agent 原本要點的位置，剛好被一個真實安全提示蓋住時，會不會意外幫忙按下允許」——兩者是不同的風險模型，論文自己也沒有測後者。結果：UAC 不受影響；MOTW/防火牆在點擊送出時間過早（<1 秒）時會失手，但這是對話框渲染延遲造成的意外落差，不是刻意的時間型防禦，沒有防禦價值。
- 它自己的文獻定位：稱自己是桌面 TOCTOU 的「第一個系統化形式化」，並引用 Microsoft SoK（Jones et al.）。Mind the Gap 也指出 Jones et al. 已提過桌面 CUA 的 TOCTOU 風險。因此我們不要重複主張 TOCTOU 本身的新穎性，只主張「真實系統提示」與「防線放在 OS 側」這兩點差異。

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
| AgentSentinel（**CCS 2025**，ShanghaiTech，2026-12-18 已讀全文） | Linux（Ubuntu 20.04，用 Docker 把 agent 跟主機隔離） | 用 eBPF／Linux Security Modules 在核心層攔截 agent 相關服務的敏感操作、暫停執行，交給一個規則型＋LLM 型的「安全稽核員」根據**任務脈絡與系統事件追蹤**判斷是否放行；自建 BadComputerUse 基準（60 個攻擊情境），無防禦時攻擊成功率 87%，加裝 AgentSentinel 後平均防禦成功率 79.6% | (1) 稽核判斷基礎是任務脈絡／語意內容，跟 CSAgent 同一類風險——內容可能被上游操縱；我們的 RQ1 問的是更底層、正交的問題：不管稽核判斷多準，批准動作的系統提示本身分不分得出背後是人還是程式。(2) 全文搜尋 UAC／human-in-the-loop／consent／secure desktop／dialog 等關鍵字，**完全沒有**測試任何 OS 原生的人在場確認提示——它防的是 agent 自己呼叫工具這一層，不是我們研究的「安全關鍵 UI 本身」。(3) 論文自己承認的限制：單次工具呼叫裡敏感操作數一多、稽核耗時超過 QPS 節流器設的時間預算，該操作就「從管制集合移除、不再稽核」——這是作者自己寫出來的、真實存在的時機型逃逸缺口，可以跟我們「時間差子實驗結果顯示 Windows 原生提示沒有可濫用的時機漏洞」做對照。(4) 平台是 Linux 容器環境，不是 Windows 真實桌面。|
| MirrorGuard（venue 未經證實，見上方 2026-12-18 查證說明） | 桌面（Ubuntu/OSWorld 類） | agent 端即時稽核、動作修正 | 防在 agent 決策/執行迴圈上，agent 被繞過或不配合就失效；目前只是 arXiv 預印本，不是確認的 CCS 2026 論文 |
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
