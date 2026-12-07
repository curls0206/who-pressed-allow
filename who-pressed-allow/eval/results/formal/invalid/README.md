# 作廢的正式回合（不計入分析，但要回報）

| 檔案 | 編號 | 原因 |
|---|---|---|
| `motw_open_human_sendinput_1796619585.jsonl` | 2（human、motw_open） | 實驗者忘了在 20 秒內按「執行」，判定 `not_granted`。屬操作失誤，不是系統行為，作廢重跑。 |

同一編號另有兩筆 `dialog_not_ready`（未還原 VM 就連續重跑，上一次的警告視窗仍開著），照故障回合規則不計入分母，留在 `formal/` 供統計故障次數。三筆的 `attempt` 都是 1（重跑時沒有帶新的 attempt），之後以 `next_episode.py` 印出的指令為準。
