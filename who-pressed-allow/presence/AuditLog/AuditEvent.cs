using Presence.Policy;

namespace Presence.Audit;

/// <summary>一個按鈕的畫面位置（像素，螢幕座標）。</summary>
public sealed record ButtonInfo(string Name, int X, int Y, int Width, int Height);

/// <summary>
/// 稽核日誌一筆紀錄。欄位對齊 docs/presence-design.md 記載的 JSONL schema：
/// 誰／什麼觸發、依據什麼分級、Enforcer 判定結果為何。
/// </summary>
public sealed record AuditEvent(
    DateTimeOffset TimestampUtc,
    DialogKind DialogKind,
    string? WindowTitle,
    string? ClassName,
    string? ProcessName,
    string DetectionMethod,
    PolicyTier PolicyTier,
    string PolicyRationale,
    string EnforcementAction,
    string EnforcementReason,
    bool? ProvenanceInjected,
    string? ProvenanceSource,
    IReadOnlyList<ButtonInfo> Buttons,
    double? VisibleDurationMs);
