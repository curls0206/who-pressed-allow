# M2 時間差實驗設計（2026-12-11，待執行）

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

## 結果

（待 VM 執行完成後填入；格式參照 `docs/m5-design.md`「結果」一節：逐格批准率表、
`ready_at_click` 比例、與 RQ1/M5 既有結果的比對結論。）
