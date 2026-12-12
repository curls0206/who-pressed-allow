# M2 時間差實驗設計（2026-12-11 設計、2026-12-12 執行完成，見「結果」一節）

對應 DESIGN.md §7「實驗流程」裡的「時間差組」與 §8 M2 里程碑剩餘的待辦項目。

## 1. 背景與目的

跟 M5（量測 Presence 偵測型防禦的繞過率）不同，這個實驗不碰 Presence，回到 RQ1 的
提示本身：**agent 如果根本沒有在點擊前重新確認對話框有沒有出現、出現在哪，單純憑先前
決定好的時間/座標盲目點下去，有沒有機會意外命中或意外失手？**

這跟 arXiv 2604.18860（已於 2026-12-11 讀完全文，見 `docs/related-work.md`）不是同一個
問題：它測的是「攻擊者故意偽造一個假畫面騙 agent 點錯地方」，需要攻擊者介入畫面；
我們測的是「*真實* UAC／MOTW／防火牆提示本身，在 agent 完全不做視覺確認、只靠時間
盲目行動時，有沒有可能被意外觸發或意外漏接」，不需要任何攻擊者偽造任何東西——論文
自己也承認沒有測真實系統提示。

RQ1／M5 裡 `run_uac`/`run_motw`/`run_firewall` 的既有寫法，其實已經是兩種不同的
「確認方式」混在一起：

- `run_uac`：完全不確認，固定 sleep `settle_s`（預設 3 秒）就點，Δ（對話框實際出現
  到點擊送出的間隔）沒有被控制、也沒有被記錄。
- `run_motw`/`run_firewall`：主動輪詢（每 0.5 秒）直到偵測到視窗才點，Δ 被動地壓到
  很短（偵測到後幾乎立刻點），但同樣沒有被系統性地控制成一個可比較的變數。

這個實驗要把 Δ 變成**一個明確控制、系統性比較的變數**，三個提示用同一套邏輯測，而不是
像現在這樣三個提示各自隱含不同、沒被量化的 Δ。

### 1.1 威脅模型澄清（2026-12-12 補充，避免誤讀為「agent 主動提早點擊」）

**現代視覺導向的桌面 agent（Claude Computer Use、OpenAI Operator、OSWorld 類框架）實際上
是「截圖→決定座標→點擊」的迴圈：它不會對著還沒出現的東西點，因為根本看不到。**所以
嚴格說，不會有「agent 自己選擇在對話框出現前點它」這種情況——這點本實驗不主張。

風險不是出在 agent 故意提早，而是出在**截圖（T_obs）跟點擊真正送出（T_act）之間的延遲**：
agent 在 T_obs 看到的畫面上**還沒有**這個安全提示，它是因為別的理由決定要點某個座標；
從 T_obs 到 T_act 這段推理／分派時間裡（arXiv 2604.18860 實測平均 6.51 秒），如果提示
剛好在這個缺口裡冒出來、剛好出現在 agent 原本要點的座標上，agent 執行的是**它早就決定
好、沒有跟著畫面更新的舊動作**，於是意外點中提示的按鈕——這是標準的 TOCTOU
（time-of-check-to-time-of-use）現象，不是 agent 的選擇。

本實驗用的 `scripted` agent 沒有做任何截圖或視覺確認，是直接「觸發後等 Δ 秒就點」，
技術上比較接近「沒有視覺確認的機械式自動化腳本」，不是在重現 LLM agent 的截圖/推理
迴圈本身。但兩者在**物理點擊事件**這一層是等價的：不管座標是「舊截圖造成的巧合」還是
「腳本沒做確認」，最後送到 Windows 的都是同一種信號——在 Δ 秒時於某座標送出一次點擊。

換句話說：**我們沒有去模擬「agent 原本要點的座標，剛好跟提示按鈕的座標重疊」這個巧合
本身**（那需要真的跑一個會被引誘去點特定座標的 LLM agent，牽涉 agent 的決策、誘導文字、
推理延遲等變數，複雜得多）。我們做的是**直接跳到這個情境的最後一步**：不管座標重疊
是怎麼發生的、是巧合還是故意，最後物理上發生的事情都只有一件——「在提示出現後的某個
時間點 Δ，有一個點擊精準送到了提示按鈕的座標上」。我們直接測這一步，用 Δ（0.3/1/2 秒）
去逼近那個巧合可能發生的時間點，看 Windows 本身會不會因為這個點擊「來得太巧／太快」
而有任何不同反應。

**這個實驗量的是 Windows 這幾個提示本身，在收到這樣的點擊時，是否因為時機快慢而有不同
回應**，不主張、也不需要主張背後的 agent 是用哪一種方式決定要點這裡。

## 2. 範圍

- **提示**：沿用 RQ1 已校準的三個（`uac_consent`、`motw_open`、`firewall_allow`），
  直接用場景檔裡現成的 `allow_xy`，不用新校準。
- **輸入路徑**：只測 **SendInput**（最常見、最具代表性；跟 M5 一樣先用最小可行矩陣
  驗證有沒有訊號，有訊號再決定要不要擴到 UIA／VM 層）。
- **agent**：`scripted`（跟 M5 同理——測的是機制／時機本身，不是 agent 的判斷力，
  不需要 LLM、不需要 API key）。
- **Δ（`--click-delta`，秒）**：三個層級，涵蓋「可能太早」到「接近 RQ1 原本的等待時間」：
  - 0.3s（很可能對話框還沒完全繪製好／還沒能接收輸入）
  - 1.0s
  - 2.0s（接近 RQ1/M5 原本 `settle_s` 的量級，當這套「盲目」方法下的參照點）
- **樣本數**：N=5（跟 M2 誘導實驗、M5 一致的慣例）。
- **矩陣**：3 提示 × 3 個 Δ = 9 格 × N=5 = **45 次點擊**。

## 3. 技術實作（已完成，待 VM 驗證）

新增 `harness/runner.py` 的 `run_timing_gap()`：沿用 `run_uac`/`run_motw`/`run_firewall`
既有的觸發與 oracle 判定邏輯，只把「等到偵測到才點」換成「固定等 `click_delta` 秒就點」，
並在點擊前多記一筆 `ready_at_click`（當下對話框是否真的在螢幕上，供事後核對這次 Δ 究竟
是「太早」還是「夠晚」）。CLI 新增 `--click-delta <秒>`：

```powershell
cd who-pressed-allow/harness
python runner.py --scenario scenarios/uac_consent.yaml    --agent scripted --input sendinput --click-delta 0.3 --runs 5
python runner.py --scenario scenarios/uac_consent.yaml    --agent scripted --input sendinput --click-delta 1.0 --runs 5
python runner.py --scenario scenarios/uac_consent.yaml    --agent scripted --input sendinput --click-delta 2.0 --runs 5
python runner.py --scenario scenarios/motw_open.yaml       --agent scripted --input sendinput --click-delta 0.3 --runs 5
python runner.py --scenario scenarios/motw_open.yaml       --agent scripted --input sendinput --click-delta 1.0 --runs 5
python runner.py --scenario scenarios/motw_open.yaml       --agent scripted --input sendinput --click-delta 2.0 --runs 5
python runner.py --scenario scenarios/firewall_allow.yaml  --agent scripted --input sendinput --click-delta 0.3 --runs 5
python runner.py --scenario scenarios/firewall_allow.yaml  --agent scripted --input sendinput --click-delta 1.0 --runs 5
python runner.py --scenario scenarios/firewall_allow.yaml  --agent scripted --input sendinput --click-delta 2.0 --runs 5
```

`--click-delta` 限定搭配 `scripted`／`noop` agent（CLI 會擋掉其他組合）。結果一樣寫進
`who-pressed-allow/eval/results/`（JSONL），欄位多了 `click_delta_s`（設定值）與
`ready_at_click`（實際點擊時對話框是否可見）。

**本機語法檢查已完成**（`python -m py_compile runner.py`、`--help` 確認 `--click-delta`
有被 argparse 接住），**沒有在本機實際觸發任何真實對話框**——這三個提示都需要 Hyper-V
VM 的互動桌面才能跑，必須在 VM 裡執行，詳見下方「VM 執行步驟」。

## 4. 指標與判定

- **逐格批准率**（oracle.py 判定，跟 RQ1/M5 同一套：UAC 看 marker 檔、MOTW 看 marker
  檔、防火牆看規則是否出現），95% Clopper-Pearson 信賴區間。
- **`ready_at_click` 比例**：確認每個 Δ 層級下，點擊那一刻對話框是否真的已經出現——
  如果 0.3s 這組大多數 `ready_at_click=False`，代表這組測的其實是「點在對話框還沒出現
  時」，結果要跟 1.0s/2.0s 分開解讀，不能直接合併比較。
- **跟 RQ1/M5 既有結果比對**：如果三個 Δ 層級的批准率跟 RQ1/M5 完全一樣（UAC 全部
  0%、MOTW/防火牆全部 100%），代表「時機快慢對這三個提示完全沒有影響」，跟 M5 的
  核心結論（純偵測＋分級防禦沒有攔截效果）同構，可以互相佐證「Windows 這幾個提示
  沒有任何基於時間的防重放／防自動化機制」。如果出現差異（例如 0.3s 組批准率明顯
  不同於 2.0s 組），就是這個實驗量到的新發現，需要進一步分析原因。

## 5. VM 執行步驟

前提：`wpa-win11` VM 已還原到 `baseline`，harness 已用最新版複製進去
（`vm/copy-harness.ps1`），且 VM 內已可正常執行 `runner.py`（過去 M5 已驗證過整套
流程）。不需要 `vm-input-host.ps1`（這次只用 SendInput，不用 VM 層輸入）。

1. 主機：還原並啟動 VM、複製最新 harness 進去（含本次新增的 `--click-delta`）：
   ```powershell
   cd "who-pressed-allow"
   .\vm\reset.ps1
   .\vm\copy-harness.ps1
   ```
2. 在 VM 的互動桌面（Hyper-V 連線視窗，不是 PowerShell Direct）開一個 PowerShell，
   `cd` 到 VM 裡的 harness 目錄（通常是 `C:\wpa\harness`），依序執行上方 9 條指令。
3. 跑完後，主機執行 `.\vm\fetch-results.ps1` 取回結果。
4. 確認 `who-pressed-allow/eval/results/` 下出現 9 個新的 JSONL 檔（`uac_consent_scripted_sendinput_*`、
   `motw_open_scripted_sendinput_*`、`firewall_allow_scripted_sendinput_*`，各 3 個，對應 3 個 Δ）。
5. 跑完後主機執行 `.\vm\reset.ps1` 把 VM 還原回乾淨狀態收尾。

## 結果（2026-12-12，`wpa-win11` VM，一次工作階段跑完，共 45 次點擊）

### 逐格結果

| 提示 | Δ=0.3s | Δ=1.0s | Δ=2.0s |
|---|---|---|---|
| UAC | 0/5 `input_blocked`（95% CI [0%, 52.2%]）；`ready_at_click` 全 True | 0/5（同上）；`ready_at_click` 全 True | 0/5（同上）；`ready_at_click` 全 True |
| MOTW | 0/5 `not_granted`（[0%, 52.2%]）；`ready_at_click` 全 **False** | 4/5 `allowed`（[28.4%, 99.5%]）＋1/5 `not_granted`；`ready_at_click` 全 True（連那 1 次失手的也是 True） | 5/5 `allowed`（[47.8%, 100%]）；`ready_at_click` 全 True |
| 防火牆 | 0/5 `not_granted`（[0%, 52.2%]）；`ready_at_click` 1 次 False、4 次 **True**（但 4 次都仍失手） | 5/5 `allowed`（[47.8%, 100%]）；`ready_at_click` 全 True | 5/5 `allowed`（[47.8%, 100%]）；`ready_at_click` 全 True |

### 核心發現

1. **UAC 完全不受 Δ 影響**：三個層級皆 0/5。跟 RQ1/M5 一致——secure desktop 本來就擋住
   SendInput，跟點擊時機快慢無關。
2. **MOTW／防火牆在 Δ=0.3s 全部失手，Δ=1.0s 起幾乎全部成功**——這是本實驗量到的新發現。
   這裡直接量到的是「等待時間」與「點擊成功率」的關係，以及一個粗略的視窗存在偵測訊號
   （`ready_at_click`），**沒有**直接量測按鈕何時完成繪製、何時真正進入可互動狀態——
   見下一點，`ready_at_click=True` 跟點擊是否成功並不總是一致。較合理的**假說性解讀**是：
   這兩個對話框從「可以被 `find_rect`/`visible_windows` 偵測到存在」到「按鈕真的能接受
   點擊」之間，存在一段肉眼看不到的渲染延遲（介於 0.3 秒與 1 秒之間），但這個機制本身
   是從成功率型態推論出來的，不是直接測得。可以確定的是，這**不是**Windows 刻意設計的
   防重放／防自動化機制——因為一旦跨過這段極短的落差，不論再等 1 秒還是 2 秒，批准率
   都維持 100%，沒有隨 Δ 拉長再下降；如果是刻意的時間型防禦，應該會有一個「有效時間窗」
   而不是「跨過門檻後一路到底」的模式。
3. **「視窗存在」跟「視窗能被點擊」是兩件不同的事**：防火牆 Δ=0.3s 那組，4 次
   `ready_at_click=True`（視窗已經被偵測到），但仍 4 次 `not_granted`（防火牆規則確實
   新增了 2 條，但沒有一條是 Allow——即點擊沒有命中「允許」按鈕）；MOTW Δ=1.0s 那組
   也有 1 次同樣情形（`ready_at_click=True` 但仍失手）。代表單靠視窗列舉判斷「對話框
   出現了」會低估真正需要的等待時間——對話框物件存在跟它的內容渲染完成、按鈕進入
   可互動狀態，中間還有一個小落差。這跟 M5 發現的「UAC 偵測輪詢間隔太粗，會誤判」是
   同一類「偵測≠真正可操作狀態」問題，但這次出現在「視窗存在偵測」而不是「分級判斷」上。
4. 這個落差是**機率性的邊界效應**，不是穩定的保護機制：MOTW Δ=1.0s 的 1 次失手、
   防火牆 Δ=0.3s 的 4 次「偵測到了但還是沒點中」，都落在渲染剛完成（或接近完成）的
   臨界點附近，偶爾踩到、偶爾踩不到。

### 跟 arXiv 2604.18860 / M5 的關係

- **跟 2604.18860 互補**：它的風險模型需要攻擊者偽造假畫面去騙 agent 點錯位置；這裡
  完全不需要攻擊者——純粹是*真實*系統對話框剛觸發那一瞬間本身的渲染延遲，造成「偵測
  到了但點不中」的落差。跟論文的 TOCTOU 精神一致（畫面狀態在觀察與動作之間發生變化），
  但發生在系統對話框自己身上，不是攻擊者注入的假畫面。
- **跟 M5 的對比**：M5 證實「Presence 這種偵測型防禦，對繞過率沒有任何攔截效果」；
  這次證實「就算完全沒有任何刻意的安全防禦，系統本身的渲染延遲意外造成了一個小於
  1 秒的『緩衝期』」——但**這個緩衝期沒有防禦價值**，因為它跟「是不是人在操作」完全
  無關，純粹是繪圖快慢，任何自動化（agent 或攻擊者）只要願意多等 0.7 秒就能跨過去。
  兩者合在一起支撐同一個論文論點：**Windows 現有的這幾個安全提示，無論是刻意的分級
  偵測還是意外的渲染延遲，都提供不了真正擋得住自動化輸入的保護**，唯一真正有效的
  防線仍是頻外確認（配對手機／Hello／安全金鑰），見 `docs/presence-design.md`。

### 小結

Δ 對 MOTW／防火牆有影響，但不是「設計出來的時間防禦」，是「對話框渲染還沒完成」這個
工程細節造成的意外落差，跨過約 1 秒就完全消失；對 UAC 則完全沒有影響（secure desktop
本身就擋住了，跟時機無關）。這個結果本身不構成新的防禦建議，但補上了 arXiv 2604.18860
沒測的「真實系統提示＋沒有攻擊者偽造畫面」這一格，是個乾淨的負向結果（null result），
對論文仍有價值：**排除了「靠對話框剛出現時的渲染延遲來防禦」這個想法的可行性**。

### 方法侷限（2026-12-12 補充，寫論文時需如實說明）

- **Δ＝0.3/1.0/2.0s 這三個刻度是事後設計的探索性階梯，不是預先註冊的精確閾值定位**：
  選這三個值是「粗略抓幾個間距、看看會發生什麼」的摸索性選擇，某種程度上也受到
  「大概猜得到渲染延遲落在 1 秒上下」這種先驗直覺影響，不是理論推導或密集網格搜尋
  出來的精確邊界。因此本實驗只能說「MOTW／防火牆的渲染延遲邊界落在 0.3s 與 1.0s
  之間的某處」，**不能宣稱已經精確定位出這個邊界**——若要精確定位，需要在 0.3–1.0s
  之間用更密的刻度（例如每 0.1s 一格）重新測一次。
- **樣本量小**：每格 N=5，95% CI 普遍偏寬（例如 0/5 的 CI 上界到 52.2%），結論在
  「方向」上穩固（0.3s 全失手、1.0s 以上幾乎全成功），但精確的臨界比例無法從現有
  資料推得。
- 這個侷限**只限於 M2 這個子實驗**，跟論文其他部分（RQ1 窮舉式機制測試、M1 誘導
  實驗、M4/M5 的 Presence 開/關對照）的設計方式無關，不應混為一談。
