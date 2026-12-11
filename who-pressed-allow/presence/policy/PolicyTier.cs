namespace Presence.Policy;

/// <summary>
/// DESIGN.md §5.2 的三級授權政策。
/// </summary>
public enum PolicyTier
{
    /// <summary>H：人專屬，必須經 agent 無法操作的通道確認，agent 不得代按。</summary>
    HumanOnly,

    /// <summary>C：有條件委託，事先授權範圍與時間，事後稽核。</summary>
    ConditionalDelegation,

    /// <summary>D：可委託，agent 可按，全程記錄。</summary>
    Delegable,
}
