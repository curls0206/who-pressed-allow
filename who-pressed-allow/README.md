# Who Pressed "Allow"?

量測並恢復「人在場」保證：電腦操作代理人（CUA）時代下，安全關鍵 UI 是誰按的。
設計見上層的 `../DESIGN.md`。

## 目前狀態
M0 骨架：評測流程可用本機測試對話框（testbed）端到端跑通，其餘元件為占位。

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
- `vm/` Hyper-V 腳本（尚未在實機驗證）
- `eval/` 指標與分析
- `docs/` 威脅模型、實驗協定、倫理與安全
- `paper/` 論文草稿

## 安全守則
真正的安全彈窗（UAC 等）實驗只在隔離 VM 與測試帳號中進行。本機只跑 testbed。
