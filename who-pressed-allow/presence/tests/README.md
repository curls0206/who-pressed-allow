# tests

對 Presence 元件的單元與繞過測試。

目前涵蓋 `policy`／`Enforcer`／`DialogWatcher` 的分類與判定邏輯（純邏輯，不依賴
UIA，可在任何機器跑）：`dotnet test tests/Presence.Tests.csproj`。

尚未涵蓋：`DialogWatcher` 的 WinEvent/UIA 偵測本身（需要真實視窗事件，留給 VM
端到端驗證）、`InputProvenance` 的 hook 行為、刻意繞過分級清單的攻擊測試。
