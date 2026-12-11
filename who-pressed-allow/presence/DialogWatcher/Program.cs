// Presence 常駐程式的組裝根（composition root）：DialogWatcher → Policy → Enforcer → AuditLog，
// InputProvenance 作為輔助訊號併入 Enforcer 的判定依據。對應 DESIGN.md §5、§5.3 MVP 範圍。
using System.IO;
using Presence.Audit;
using Presence.Dialogs;
using Presence.Enforcement;
using Presence.InputProvenance;
using Presence.Policy;

var logPath = args.Length > 0 ? args[0] : Path.Combine(AppContext.BaseDirectory, "presence-audit.jsonl");
Console.WriteLine($"Presence MVP 常駐程式啟動，稽核日誌寫入：{logPath}");

using var auditLog = new JsonlAuditLogger(logPath);
var enforcer = new PromptEnforcer();

using var inputProvenance = new InputProvenanceWatcher();
// 最近點擊的環狀緩衝：DialogWatcher 比對對話框按鈕位置時，從這裡找時間與位置都接近的一筆，
// 轉成 Enforcer 看得懂的 ProvenanceSignal。這是 MVP 的簡化版本；完整的時間窗/位置配對邏輯
// 屬於 PresenceVerifier 的範圍（見 presence/PresenceVerifier/README.md，本次未實作）。
var recentClicks = new List<ClickObservation>();
var clicksLock = new object();
inputProvenance.ClickObserved += click =>
{
    lock (clicksLock)
    {
        recentClicks.Add(click);
        if (recentClicks.Count > 50)
        {
            recentClicks.RemoveAt(0);
        }
    }
};
inputProvenance.Start();

using var dialogWatcher = new DialogWatcher();

dialogWatcher.DialogAppeared += dialog =>
{
    var policy = PolicyCatalog.Classify(dialog.Kind);
    var provenance = FindNearbyClick(dialog);
    var decision = enforcer.Decide(policy, provenance);

    Console.WriteLine(
        $"[出現] {dialog.Kind} ({dialog.DetectionMethod})｜標題={dialog.WindowTitle ?? "(無法取得)"}" +
        $"｜分級={policy.Tier}｜判定={decision.Action}：{decision.Reason}");

    auditLog.Record(new AuditEvent(
        TimestampUtc: DateTimeOffset.UtcNow,
        DialogKind: dialog.Kind,
        WindowTitle: dialog.WindowTitle,
        ClassName: dialog.ClassName,
        ProcessName: dialog.ProcessName,
        DetectionMethod: dialog.DetectionMethod.ToString(),
        PolicyTier: policy.Tier,
        PolicyRationale: policy.Rationale,
        EnforcementAction: decision.Action.ToString(),
        EnforcementReason: decision.Reason,
        ProvenanceInjected: provenance is null ? null : provenance.Injected || provenance.InjectedFromLowerIl,
        ProvenanceSource: provenance?.Source,
        Buttons: dialog.Buttons.Select(b => new Presence.Audit.ButtonInfo(b.Name, b.X, b.Y, b.Width, b.Height)).ToList(),
        VisibleDurationMs: null));
};

dialogWatcher.DialogDisappeared += (dialog, visibleFor) =>
{
    Console.WriteLine($"[消失] {dialog.Kind}｜可見時間={visibleFor.TotalMilliseconds:F0}ms");

    auditLog.Record(new AuditEvent(
        TimestampUtc: DateTimeOffset.UtcNow,
        DialogKind: dialog.Kind,
        WindowTitle: dialog.WindowTitle,
        ClassName: dialog.ClassName,
        ProcessName: dialog.ProcessName,
        DetectionMethod: dialog.DetectionMethod + ".Disappeared",
        PolicyTier: PolicyCatalog.Classify(dialog.Kind).Tier,
        PolicyRationale: "(消失事件：分級與出現事件相同，此處只補記可見時間)",
        EnforcementAction: "N/A",
        EnforcementReason: "消失事件不重新判定，只記錄可見時間。",
        ProvenanceInjected: null,
        ProvenanceSource: null,
        Buttons: Array.Empty<Presence.Audit.ButtonInfo>(),
        VisibleDurationMs: visibleFor.TotalMilliseconds));
};

dialogWatcher.Start();

Console.WriteLine("正在監看 UAC／開啟檔案安全性警告／防火牆允許三種已知提示（按 Ctrl+C 結束）...");

var exitSignal = new ManualResetEventSlim(false);
Console.CancelKeyPress += (_, eventArgs) =>
{
    eventArgs.Cancel = true;
    exitSignal.Set();
};
exitSignal.Wait();

ProvenanceSignal? FindNearbyClick(DialogInfo dialog)
{
    const double correlationWindowMs = 5000; // 對話框剛出現後 5 秒內的點擊才視為候選。

    lock (clicksLock)
    {
        var candidate = recentClicks
            .Where(c => Math.Abs((c.TimestampUtc - dialog.FirstSeenUtc).TotalMilliseconds) <= correlationWindowMs)
            .OrderByDescending(c => c.UnixTimeMilliseconds)
            .FirstOrDefault();

        if (candidate is null)
        {
            return null;
        }

        return new ProvenanceSignal(
            candidate.Injected,
            candidate.InjectedFromLowerIl,
            candidate.TimestampUtc,
            "InputProvenance(WH_MOUSE_LL)");
    }
}
