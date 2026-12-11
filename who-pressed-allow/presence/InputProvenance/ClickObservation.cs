namespace Presence.InputProvenance;

/// <summary>
/// 一次滑鼠左鍵按下事件，帶 Windows 回報的注入旗標。
/// 誠實限制（DESIGN.md §4）：這兩個旗標只能看到 T1（SendInput/UIA 等使用者層合成輸入）；
/// T3（VM/遠端層）與 T4（實體 HID 模擬器）的輸入在軟體層就是「真實輸入」，不會帶旗標。
/// </summary>
public sealed record ClickObservation(
    long UnixTimeMilliseconds,
    int X,
    int Y,
    bool Injected,
    bool InjectedFromLowerIl)
{
    public DateTimeOffset TimestampUtc => DateTimeOffset.FromUnixTimeMilliseconds(UnixTimeMilliseconds);
}
