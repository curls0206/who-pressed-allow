namespace Presence.Enforcement;

/// <summary>
/// Enforcer 看到的輸入來源訊號（輔助訊號，非主防禦——見 DESIGN.md §4 誠實限制：
/// T3/T4 的合成輸入在軟體層與真實輸入無法區分）。由 DialogWatcher 從 InputProvenance
/// 的點擊事件中，挑出時間與位置都落在對話框按鈕附近的那一筆，轉成此輕量結構，
/// 讓 Enforcer 不需要依賴 InputProvenance 的實作細節。
/// </summary>
public sealed record ProvenanceSignal(
    bool Injected,
    bool InjectedFromLowerIl,
    DateTimeOffset ObservedAtUtc,
    string Source);
