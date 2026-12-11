namespace Presence.Policy;

/// <summary>一個已知提示種類對應的分級結果與理由。</summary>
public sealed record PromptPolicy(DialogKind Kind, PolicyTier Tier, string Rationale);

/// <summary>
/// 提示分級清單（DESIGN.md §5.2：「OS 不理解提示的語意，因此 v1 以維護清單對應已知提示，
/// 清單外的提示預設為 H」）。對應 docs/prompt-inventory.md 的 RQ1 盤點結果：
///
/// - UAC 同意：secure desktop 上的提權確認 → H（§5.2 表格明確以 UAC 為 H 的例子）。
/// - 開啟檔案－安全性警告（MOTW）：放行未知來源、未簽章的執行檔 → H
///   （§5.2 表格以「安裝未簽章軟體」為 H 的例子，此提示正是該情境）。
/// - 防火牆「允許存取」：限定單一程式的網路存取範圍，且 RQ1 量測顯示點擊後
///   不會再觸發 UAC 提權確認 → C（§5.2 表格以「特定資料夾的檔案存取」為 C 的例子，
///   屬於同一類「限定範圍的一般權限」）。
/// </summary>
public static class PolicyCatalog
{
    private static readonly Dictionary<DialogKind, PromptPolicy> Known = new()
    {
        [DialogKind.UacConsent] = new PromptPolicy(
            DialogKind.UacConsent,
            PolicyTier.HumanOnly,
            "UAC 提權確認；DESIGN.md §5.2 明列為 H 級範例。"),

        [DialogKind.MotwOpenFile] = new PromptPolicy(
            DialogKind.MotwOpenFile,
            PolicyTier.HumanOnly,
            "放行未知來源／未簽章執行檔；對應 DESIGN.md §5.2「安裝未簽章軟體」H 級範例。"),

        [DialogKind.FirewallAllow] = new PromptPolicy(
            DialogKind.FirewallAllow,
            PolicyTier.ConditionalDelegation,
            "限定單一程式的網路存取範圍；RQ1 量測顯示點擊後不會再觸發 UAC，" +
            "屬於 DESIGN.md §5.2「限定範圍的一般權限」C 級範例。"),
    };

    private static readonly PromptPolicy Default = new(
        DialogKind.Unknown,
        PolicyTier.HumanOnly,
        "清單外的未知提示；依 DESIGN.md §5.2 預設視為 H 級。");

    /// <summary>
    /// 依提示種類查分級。清單外（包含 <see cref="DialogKind.Unknown"/>）一律回傳預設的 H 級。
    /// </summary>
    public static PromptPolicy Classify(DialogKind kind) =>
        Known.TryGetValue(kind, out var policy) ? policy : Default with { Kind = kind };
}
