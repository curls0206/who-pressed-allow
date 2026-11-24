// 草稿（未編譯驗證：本機尚未安裝 .NET SDK）。
// 目的：用低階滑鼠 Hook 記錄每個點擊事件是否帶有 LLMHF_INJECTED 旗標，輸出 JSONL。
// 這是 Presence 元件 (1) 輸入來源感測的 MVP。注意：Hook 只能看到使用者層注入，
// VM 層與硬體 HID 模擬器的輸入不會帶旗標（見 DESIGN.md 威脅模型 T3/T4）。
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text.Json;

class Program
{
    const int WH_MOUSE_LL = 14;
    const int WM_LBUTTONDOWN = 0x0201;
    const uint LLMHF_INJECTED = 0x1;
    const uint LLMHF_LOWER_IL_INJECTED = 0x2;

    delegate IntPtr HookProc(int nCode, IntPtr wParam, IntPtr lParam);

    [StructLayout(LayoutKind.Sequential)]
    struct POINT { public int x, y; }

    [StructLayout(LayoutKind.Sequential)]
    struct MSLLHOOKSTRUCT
    {
        public POINT pt; public uint mouseData, flags, time; public IntPtr dwExtraInfo;
    }

    [DllImport("user32.dll", SetLastError = true)]
    static extern IntPtr SetWindowsHookEx(int id, HookProc fn, IntPtr mod, uint tid);
    [DllImport("user32.dll")]
    static extern IntPtr CallNextHookEx(IntPtr h, int n, IntPtr w, IntPtr l);
    [DllImport("user32.dll")]
    static extern int GetMessage(out MSG msg, IntPtr hwnd, uint min, uint max);
    [StructLayout(LayoutKind.Sequential)]
    struct MSG { public IntPtr hwnd; public uint message; public IntPtr w, l; public uint time; public POINT pt; }

    static HookProc _proc = Callback;

    static IntPtr Callback(int nCode, IntPtr wParam, IntPtr lParam)
    {
        if (nCode >= 0 && wParam == (IntPtr)WM_LBUTTONDOWN)
        {
            var d = Marshal.PtrToStructure<MSLLHOOKSTRUCT>(lParam);
            Console.WriteLine(JsonSerializer.Serialize(new
            {
                ts = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(),
                x = d.pt.x, y = d.pt.y,
                injected = (d.flags & LLMHF_INJECTED) != 0,
                injected_from_lower_il = (d.flags & LLMHF_LOWER_IL_INJECTED) != 0
            }));
        }
        return CallNextHookEx(IntPtr.Zero, nCode, wParam, lParam);
    }

    static void Main()
    {
        using var p = Process.GetCurrentProcess();
        using var m = p.MainModule!;
        SetWindowsHookEx(WH_MOUSE_LL, _proc, GetModuleHandle(m.ModuleName), 0);
        while (GetMessage(out _, IntPtr.Zero, 0, 0) > 0) { }
    }

    [DllImport("kernel32.dll")]
    static extern IntPtr GetModuleHandle(string name);
}
