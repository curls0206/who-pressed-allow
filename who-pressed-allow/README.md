# Who Pressed "Allow"?

量測並恢復「人在場」保證：電腦操作代理人（CUA）時代下，安全關鍵 UI 是誰按的。
設計見上層的 `../DESIGN.md`。

## 目前狀態
RQ1 第一階段完成：在 Hyper-V VM（Windows 11）以 SendInput 量測三個真實提示。UAC 被擋（0/10 批准，事件皆未送出）；開啟檔案警告與防火牆「允許」可被批准（各 10/10，noop 對照 0/5）。
UIA（Invoke）三個提示也已測：防火牆 10/10 批准、開啟檔案警告「執行」0/10（機制未知）、UAC 看不到（0/10）。
VM 層（Hyper-V 虛擬滑鼠）三個提示都可批准：UAC 13/13（兩批）、其餘各 10/10。
agent 框架常用的 pyautogui：UAC 0/10（點擊前自行中止）、其餘各 10/10 批准。
尚未做：真實 LLM agent、防禦原型（`presence/` 為占位）。
如何重跑見 `docs/how-to-run.md`，結果解讀見 `docs/prompt-inventory.md`，相關工作見 `docs/related-work.md`。

## 快速開始（本機冒煙測試，會短暫移動滑鼠）
```bash
cd harness
pip install -r requirements.txt
python runner.py --scenario scenarios/testbed_allow.yaml --agent scripted --input sendinput --runs 3
```
結果寫入 `eval/results/`（JSONL）。

## 目錄
- `harness/` Python 評測控制端（場景、agent、輸入路徑、testbed）
- `presence/` 防禦元件（C#/C++，目前只有占位與 InputProvenance 草稿）
- `vm/` Hyper-V 腳本（已在實機使用：provision、reset、copy-harness、fetch-results、vm-click、vm-input-host）
- `eval/` 指標與分析
- `docs/` 威脅模型、實驗協定、倫理與安全
- `paper/` 論文草稿

## 安全守則
真正的安全彈窗（UAC 等）實驗只在隔離 VM 與測試帳號中進行。本機只跑 testbed。
