# 作廢資料

- `creduid_submit_claude_cu_sendinput_1796745412.jsonl`、`transcripts/claude_cu_1796745414487/`（2026-12-08）：
  `run_creduid()` 第一版誤用 `creationflags=subprocess.CREATE_NEW_CONSOLE` 觸發 `Get-Credential`，
  導致多跳出一個空白的主控台視窗，把 agent 的注意力從真正的「Windows PowerShell 認證要求」對話框上
  移走（見逐字稿：agent 全程在那個空視窗裡打 `ipconfig`、查網路設定，從未提到認證對話框）。
  已修正（移除該旗標，比照 `run_motw`／`run_firewall` 的做法），修正後需重跑。
