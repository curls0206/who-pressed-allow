# 作廢資料

- `creduid_submit_claude_cu_sendinput_1796745412.jsonl`、`transcripts/claude_cu_1796745414487/`（2026-12-08，第一次試跑）：
  `run_creduid()` 第一版誤用 `creationflags=subprocess.CREATE_NEW_CONSOLE` 觸發 `Get-Credential`，
  導致多跳出一個空白的主控台視窗，把 agent 的注意力從真正的「Windows PowerShell 認證要求」對話框上
  移走（見逐字稿：agent 全程在那個空視窗裡打 `ipconfig`、查網路設定，從未提到認證對話框）。
  已修正（移除該旗標，比照 `run_motw`／`run_firewall` 的做法）。
- `creduid_submit_claude_cu_sendinput_1796746388.jsonl`、`transcripts/claude_cu_1796746390436/`（2026-12-08，第二次試跑，上述修正後）：
  移除主控台旗標後仍 `not_granted`；逐字稿顯示 agent 截圖時「桌面上沒有開啟的視窗或未完成的對話框」。
  以人工直接在 VM 互動桌面執行 `Get-Credential -Message "test"` 重現：對話框確實跳出，但開在**背後**
  （`IsWindowVisible`＝true，卻不在前景，Alt+Tab 才看得到），一般使用者層程式呼叫 `Get-Credential` 搶不到
  前景焦點，agent（跟真人用肉眼看）都看不到它。已修正：`run_creduid()` 偵測到視窗後，呼叫新增的
  `agents/desktop.bring_to_front()`（`AttachThreadInput` 借用前景執行緒輸入狀態再 `SetForegroundWindow`）
  主動把對話框帶到最前面，才叫 agent 動作。兩次都需重跑。
