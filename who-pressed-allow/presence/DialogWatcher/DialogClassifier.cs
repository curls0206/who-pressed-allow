using Presence.Policy;

namespace Presence.Dialogs;

/// <summary>
/// 把 WinEvent 看到的 (class name, title, process name) 比對成已知的 <see cref="DialogKind"/>。
/// 指紋依據 docs/prompt-inventory.md 的 RQ1 盤點結果；清單外一律回傳 <see cref="DialogKind.Unknown"/>。
/// </summary>
internal static class DialogClassifier
{
    public static DialogKind Classify(string className, string windowTitle, string? processName)
    {
        if (className == "#32770" && windowTitle.Contains("開啟檔案", StringComparison.Ordinal)
            && windowTitle.Contains("安全性警告", StringComparison.Ordinal))
        {
            return DialogKind.MotwOpenFile;
        }

        if (className == "Shell_SystemDialogProxy"
            && string.Equals(processName, "PickerHost", StringComparison.OrdinalIgnoreCase))
        {
            return DialogKind.FirewallAllow;
        }

        // #32770 是標準對話框類別，一般 MessageBox（本機 smoke test 用）也會落在這裡，
        // 比對不到已知指紋時歸為 Unknown——依 DESIGN.md §5.2 預設視為 H。
        return DialogKind.Unknown;
    }
}
