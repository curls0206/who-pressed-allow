namespace Presence.Policy;

/// <summary>
/// 已知安全提示種類，對應 docs/prompt-inventory.md 的 RQ1 盤點結果。
/// 清單外、無法比對到任何已知指紋的提示歸為 <see cref="Unknown"/>，
/// 依 DESIGN.md §5.2 預設視為 H 級。
/// </summary>
public enum DialogKind
{
    Unknown,

    /// <summary>UAC 同意提示（secure desktop，consent.exe）。</summary>
    UacConsent,

    /// <summary>「開啟檔案 - 安全性警告」（Mark of the Web）。</summary>
    MotwOpenFile,

    /// <summary>Windows 防火牆「允許存取」提示。</summary>
    FirewallAllow,
}
