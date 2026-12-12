# RQ1 跨版本確認：在第二台非 Insider Windows 11 VM 重跑量測矩陣（2026-12-12，預先登記，未執行）

## 動機
既有 RQ1 量測矩陣（第 \ref{sec:rq1} 節、`docs/experiment-protocol.md`）的全部結果
都來自**同一台** Windows 11 Insider build 虛擬機。ChatGPT 的評論指出：單一系統版本
無法排除「這個落差是這個特定 build 的行為，不是 Windows 11 的一般行為」這個替代
解釋。本實驗用一台**一般發行版（非 Insider）**的 Windows 11 VM，重跑 RQ1 的核心
量測格，確認「UAC 擋下 T1 輸入、MOTW／防火牆不擋」這個主結果能否跨版本重現。

**這不是本研究的核心貢獻，是強化 RQ1 外部效度的加分項**；是否執行取決於截稿前
的時間餘裕，且所有 VM 建置與操作必須由使用者手動完成，本文件只負責設計與
事後分析。

## 預先登記的假設（跑之前凍結）
- **H2**：在非 Insider 的 Windows 11 一般發行版上，UAC（SendInput）批准率仍為
  0/N；MOTW 開啟檔案與防火牆允許（SendInput）批准率仍顯著高於 0（沿用既有
  「幾乎全部批准」的量級，不要求數字完全相同）。
- 只檢驗**方向性與量級是否一致**，不檢驗兩台 VM 的批准率在統計上「完全相等」
  ——不同 build 之間本來就可能有微小的時序或 UI 差異，重點是本研究的核心落差
  （UAC 有擋、MOTW／防火牆沒擋）是否仍然存在。

## 設計（固定，不得依結果調整）
- **VM 版本**：下載目前 Microsoft 官方公開的 Windows 11 一般發行版 ISO（非
  Windows Insider Program 的任何環），版本與建置編號在報告中如實記錄
  （例如執行 `winver` 或 `[System.Environment]::OSVersion` 讀取）。
- **範圍縮小為核心格**：不需要重跑完整的四條輸入路徑矩陣，只重跑**最能代表
  核心發現的一條輸入路徑**：T1 的 SendInput（表~\ref{tab:rq1} 的第一行），
  三個提示（UAC、MOTW、防火牆）都測。省下的時間不去重測 UI
  Automation／pyautogui／VM 層輸入——這些路徑在既有 VM 上已經各自有獨立的
  技術限制說明（詳見第 \ref{sec:rq1} 節表注），不是本次要確認的核心落差。
- **每格重複數**：N=10（與原 RQ1 的 UAC／MOTW／防火牆格一致，方便直接比較
  信賴區間），3 個提示 × 10 = **30 回合**，加上 noop 負對照各 5 次（15 回合）。
- **環境建置**：沿用 `docs/how-to-run.md` 第 0 節的一次性建置流程（新帳號、
  固定解析度 1024×768、暫停 Windows Update、安裝 Python），但 VM 來源 ISO
  換成一般發行版；建置完成後同樣拍一個 `baseline` 快照，供確認性批次還原用。
- **harness／座標**：既有 `oracle.py`、`runner.py`、`scenarios/*.yaml` 原樣沿用，
  不改程式邏輯（跟原 VM 版本一致）；按鈕座標需要在新 VM 上**重新校準**
  （`tools/cursor_pos.py`、`tools/cal_firewall.py`），因為解析度缩放或系統縮放
  比例即使設定相同，不同 build 仍可能有細微像素差異——這本身也是一個誠實的
  方法附註：重新校準的需要，間接說明座標型方案對環境變動的敏感度。

## 執行步驟（摘要，細節見 `docs/how-to-run.md`）
1. **[主機]** 在另一台乾淨的 Hyper-V VM（建議命名 `wpa-win11-ga`，與既有
   `wpa-win11` 區分）安裝一般發行版 Windows 11；其餘步驟同
   `docs/how-to-run.md` 第 0 節。
2. **[主機→VM]** `vm\copy-harness.ps1` 複製 harness；拍 `baseline` 快照。
3. **[VM]** 重新校準按鈕座標，寫入新的 `calib_firewall.json`（與原 VM 的校準檔
   分開存放，標明是哪一台 VM、哪個 build）。
4. **[VM]** 依 `docs/how-to-run.md` 表格的指令，對 UAC／MOTW／防火牆三個場景
   各跑 `--agent scripted --runs 10` 與 `--agent noop --runs 5`（UAC 的
   SendInput 一次只跑一回合，做 10 次，見原文件該節說明）。
5. **[主機]** `vm\fetch-results.ps1` 取回結果，存到
   `eval/results/rq1-second-build/`（獨立目錄，不與原 VM 結果混在一起）。

## 分析計畫（跑之前寫死）
1. 用 `eval/metrics.py` 對新批次算 Clopper–Pearson 95% 信賴區間，格式與
   表~\ref{tab:rq1} 一致。
2. 把新批次的三個數字（UAC／MOTW／防火牆的 SendInput 批准率）與原 VM 的同
   一行**並列**呈現（例如論文附錄新增一個小表），不合併成同一個分母——兩台
   VM 是獨立樣本，合併會混淆「同一總體的重複測量」與「跨版本重現」兩種不同
   的推論。
3. 若三個數字的方向性與量級都一致：在限制段落把「單一虛擬機」的限制從
   「全部實驗僅一台 VM」改寫為「RQ1 核心格已在第二台非 Insider VM 確認方向
   一致，RQ2／M2／M5 仍僅單一 VM」，精確縮小限制的範圍而非整段拿掉。
4. 若不一致：如實報告差異，並討論可能原因（build 差異、UI 時序差異、校準
   誤差），不得略而不談或悄悄棄用新批次的數字。

## 誠實限制（寫進論文時沿用）
- 本實驗只測 SendInput 一條輸入路徑，不是完整矩陣的跨版本重現；若要主張
  「整個矩陣都跨版本一致」需要更大的工作量，超出本次加分項的範圍。
- 兩台 VM 的 CPU／記憶體配置、網路環境若有差異，可能影響防火牆對話框出現
  的時間（第 \ref{sec:m2} 節的時間差子實驗顯示這類時序本身就有約一秒的
  落差），解讀跨版本差異時需把這點列為替代解釋之一。
- 若因時間不足未執行本實驗，論文的「未來工作」段落可直接引用本文件作為
  已設計但未執行的後續工作。
