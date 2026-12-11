# InputProvenance

輸入來源訊號（輔助，非主防禦）：WH_MOUSE_LL hook 標記每次左鍵點擊是否帶
`LLMHF_INJECTED`／`LLMHF_LOWER_IL_INJECTED` 旗標。M4 MVP 已實作並編譯執行確認。

`InputProvenanceWatcher` 可被 `DialogWatcher` 當函式庫參考使用；`Program.cs` 保留
獨立執行模式（印出 JSONL 到 stdout），方便單獨除錯。

**誠實限制**（DESIGN.md §4）：這兩個旗標只對 T1（SendInput/UIA 等使用者層合成輸入）
有效；T3（VM/遠端層）、T4（實體 HID 模擬器）的輸入在這一層看起來就是真實輸入，
`injected == false` 不能當作人在場的證據。詳見 `docs/presence-design.md`。
