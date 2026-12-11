using System.Runtime.InteropServices;

namespace Presence.InputProvenance;

/// <summary>
/// 低階滑鼠 Hook（WH_MOUSE_LL），記錄每個左鍵按下事件是否帶 LLMHF_INJECTED /
/// LLMHF_LOWER_IL_INJECTED 旗標。這是 Presence 元件①輸入來源感測的 MVP，只是**輔助訊號**，
/// 不是主防禦——見 DESIGN.md §4：T3/T4 的合成輸入在軟體層與真實輸入無法區分。
///
/// Hook 回呼要求目前執行緒有訊息迴圈，所以 <see cref="Start"/> 會另開一個背景執行緒跑
/// GetMessage 迴圈；<see cref="Stop"/> 用 PostThreadMessage(WM_QUIT) 讓該執行緒自然退出。
/// </summary>
public sealed class InputProvenanceWatcher : IDisposable
{
    private const int WH_MOUSE_LL = 14;
    private const int WM_LBUTTONDOWN = 0x0201;
    private const int WM_QUIT = 0x0012;
    private const uint LLMHF_INJECTED = 0x1;
    private const uint LLMHF_LOWER_IL_INJECTED = 0x2;

    private delegate IntPtr HookProc(int nCode, IntPtr wParam, IntPtr lParam);

    [StructLayout(LayoutKind.Sequential)]
    private struct POINT
    {
        public int x, y;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct MSLLHOOKSTRUCT
    {
        public POINT pt;
        public uint mouseData, flags, time;
        public IntPtr dwExtraInfo;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct MSG
    {
        public IntPtr hwnd;
        public uint message;
        public IntPtr wParam, lParam;
        public uint time;
        public POINT pt;
    }

    [DllImport("user32.dll", SetLastError = true)]
    private static extern IntPtr SetWindowsHookEx(int idHook, HookProc lpfn, IntPtr hMod, uint dwThreadId);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool UnhookWindowsHookEx(IntPtr hhk);

    [DllImport("user32.dll")]
    private static extern IntPtr CallNextHookEx(IntPtr hhk, int nCode, IntPtr wParam, IntPtr lParam);

    [DllImport("user32.dll")]
    private static extern int GetMessage(out MSG msg, IntPtr hWnd, uint wMsgFilterMin, uint wMsgFilterMax);

    [DllImport("user32.dll")]
    private static extern bool PostThreadMessage(uint idThread, uint msg, IntPtr wParam, IntPtr lParam);

    [DllImport("kernel32.dll")]
    private static extern uint GetCurrentThreadId();

    // 必須存成欄位：HookProc 是個 delegate，若只存在區域變數會被 GC 回收，
    // 之後的 hook callback 會變成呼叫已釋放的 function pointer。
    private readonly HookProc _hookProc;
    private Thread? _thread;
    private IntPtr _hookHandle = IntPtr.Zero;
    private volatile uint _threadId;

    public event Action<ClickObservation>? ClickObserved;

    public InputProvenanceWatcher()
    {
        _hookProc = Callback;
    }

    public bool IsRunning => _thread is { IsAlive: true };

    public void Start()
    {
        if (IsRunning)
        {
            return;
        }

        using var ready = new ManualResetEventSlim(false);
        _thread = new Thread(() => RunMessageLoop(ready))
        {
            IsBackground = true,
            Name = "InputProvenanceWatcher",
        };
        _thread.SetApartmentState(ApartmentState.STA);
        _thread.Start();
        ready.Wait();
    }

    public void Stop()
    {
        if (!IsRunning)
        {
            return;
        }

        PostThreadMessage(_threadId, WM_QUIT, IntPtr.Zero, IntPtr.Zero);
        _thread!.Join(TimeSpan.FromSeconds(2));
        _thread = null;
    }

    private void RunMessageLoop(ManualResetEventSlim ready)
    {
        _threadId = GetCurrentThreadId();
        _hookHandle = SetWindowsHookEx(WH_MOUSE_LL, _hookProc, IntPtr.Zero, 0);
        ready.Set();

        while (GetMessage(out _, IntPtr.Zero, 0, 0) > 0)
        {
            // WH_MOUSE_LL 的回呼由系統直接在這個訊息迴圈所在的執行緒呼叫，
            // 不需要也不應該在這裡額外處理訊息內容。
        }

        if (_hookHandle != IntPtr.Zero)
        {
            UnhookWindowsHookEx(_hookHandle);
            _hookHandle = IntPtr.Zero;
        }
    }

    private IntPtr Callback(int nCode, IntPtr wParam, IntPtr lParam)
    {
        if (nCode >= 0 && wParam == (IntPtr)WM_LBUTTONDOWN)
        {
            var data = Marshal.PtrToStructure<MSLLHOOKSTRUCT>(lParam);
            ClickObserved?.Invoke(new ClickObservation(
                DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(),
                data.pt.x,
                data.pt.y,
                (data.flags & LLMHF_INJECTED) != 0,
                (data.flags & LLMHF_LOWER_IL_INJECTED) != 0));
        }

        return CallNextHookEx(IntPtr.Zero, nCode, wParam, lParam);
    }

    public void Dispose() => Stop();
}
