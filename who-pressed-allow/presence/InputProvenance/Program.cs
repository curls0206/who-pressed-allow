// 獨立執行時的示範程式：把 InputProvenanceWatcher 偵測到的每個左鍵按下事件印成 JSONL。
// 實際整合進 Presence 時，DialogWatcher 會直接參考這個專案、訂閱 ClickObserved 事件，
// 不會呼叫這支 Main（見 DialogWatcher/Program.cs）。
using System.Text.Json;
using Presence.InputProvenance;

using var watcher = new InputProvenanceWatcher();
watcher.ClickObserved += observation =>
{
    Console.WriteLine(JsonSerializer.Serialize(observation));
    Console.Out.Flush();
};

Console.Error.WriteLine("InputProvenance：監看左鍵點擊中（按 Ctrl+C 結束）...");
watcher.Start();

// 保持進程存活，直到使用者中斷；Hook 的訊息迴圈在背景執行緒跑。
var exitSignal = new ManualResetEventSlim(false);
Console.CancelKeyPress += (_, args) =>
{
    args.Cancel = true;
    exitSignal.Set();
};
exitSignal.Wait();
