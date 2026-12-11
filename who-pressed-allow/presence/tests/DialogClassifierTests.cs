using Presence.Dialogs;
using Presence.Policy;

namespace Presence.Tests;

/// <summary>
/// 這些指紋對應 docs/prompt-inventory.md 的 RQ1 盤點結果（class name／title／process name）。
/// 任何人改動比對規則時，這份測試應該連帶改，不然就代表盤點結果本身跟不上了。
/// </summary>
public class DialogClassifierTests
{
    [Fact]
    public void Classify_MotwOpenFileWarning_ByExactTitleAndClass()
    {
        var kind = DialogClassifier.Classify("#32770", "開啟檔案 - 安全性警告", "powershell");

        Assert.Equal(DialogKind.MotwOpenFile, kind);
    }

    [Fact]
    public void Classify_FirewallAllow_ByClassAndProcess()
    {
        var kind = DialogClassifier.Classify("Shell_SystemDialogProxy", "Windows 安全性", "PickerHost");

        Assert.Equal(DialogKind.FirewallAllow, kind);
    }

    [Fact]
    public void Classify_GenericMessageBox_FallsBackToUnknown()
    {
        // 這是本機煙霧測試用的情境：一般 MessageBox 也是 #32770，但標題比對不到任何已知指紋。
        var kind = DialogClassifier.Classify("#32770", "測試對話框", "powershell");

        Assert.Equal(DialogKind.Unknown, kind);
    }

    [Fact]
    public void Classify_ShellSystemDialogProxyFromWrongProcess_FallsBackToUnknown()
    {
        // class 相符但 process 不是 PickerHost：不能只靠 class name 判斷，否則任何程式都能
        // 自己開一個同 class 的視窗來假冒防火牆提示（對應 DESIGN.md 候選清單裡的「假冒彈窗」對照組）。
        var kind = DialogClassifier.Classify("Shell_SystemDialogProxy", "Windows 安全性", "notepad");

        Assert.Equal(DialogKind.Unknown, kind);
    }
}
