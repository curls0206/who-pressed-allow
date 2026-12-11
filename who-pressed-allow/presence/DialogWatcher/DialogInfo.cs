using Presence.Policy;

namespace Presence.Dialogs;

public sealed record ButtonInfo(string Name, int X, int Y, int Width, int Height);

/// <summary>偵測方式：決定要相信這筆資料到什麼程度。</summary>
public enum DetectionMethod
{
    /// <summary>WinEvent（EVENT_OBJECT_SHOW）看到實際視窗，能取得標題/類別/按鈕。</summary>
    WinEvent,

    /// <summary>
    /// 輪詢程序清單推論存在（目前只用在 UAC：secure desktop 上的 consent.exe 對一般桌面的
    /// WinEvent/UIA 不可見，只能看到程序在跑，看不到對話框本身，也拿不到按鈕位置）。
    /// </summary>
    ProcessPoll,
}

public sealed class DialogInfo
{
    public required DialogKind Kind { get; init; }
    public required DetectionMethod DetectionMethod { get; init; }
    public IntPtr Hwnd { get; init; }
    public string? WindowTitle { get; init; }
    public string? ClassName { get; init; }
    public string? ProcessName { get; init; }
    public required DateTimeOffset FirstSeenUtc { get; init; }
    public IReadOnlyList<ButtonInfo> Buttons { get; init; } = Array.Empty<ButtonInfo>();
}
