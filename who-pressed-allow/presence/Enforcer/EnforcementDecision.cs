namespace Presence.Enforcement;

public enum EnforcementAction
{
    /// <summary>放行：agent 可以（或已經）按下。</summary>
    Allow,

    /// <summary>拒絕：主動擋下，不讓這個動作算數（MVP 尚未接任何能真正擋下按鍵的機制，見 README）。</summary>
    Deny,

    /// <summary>升級：需要人用 agent 無法操作的通道確認；本 MVP 沒有該通道，等同阻擋。</summary>
    Escalate,
}

public sealed record EnforcementDecision(EnforcementAction Action, string Reason);
