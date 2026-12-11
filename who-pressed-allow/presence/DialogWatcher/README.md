# DialogWatcher

偵測安全 UI 出現、按鈕位置、可見時間（UIA/WinEvent）。M4 MVP 已實作，詳見
`docs/presence-design.md`。

同時是整條 Presence 管線的組裝根（`Program.cs`）：接起
`DialogWatcher → Policy → Enforcer → AuditLog`，並把 `InputProvenance` 的點擊事件
當輔助訊號併入。執行 `dotnet run --project DialogWatcher` 啟動常駐程式。

本機煙霧測試（一般 `MessageBox`）已驗證整條鏈可動；三個真實提示（UAC、MOTW、防火牆）
要在 Hyper-V VM `wpa-win11` 裡測，尚未執行。
