// T2（具 UIAccess 或無障礙權限的輸入路徑，見 docs/threat-model.md 第 34 行）量測用探針。
//
// 跟 harness/input_paths/sendinput.py、uia.py 做的事完全一樣（同一組螢幕座標：SendInput 合成
// 滑鼠事件，或找出該點的 UIA 元素後呼叫 InvokePattern.Invoke），差別只在於「這支程式本身」
// 是否具備 UIAccess：簽章、放在受信任路徑、manifest 內 uiAccess="true"（見 app.manifest）。
// 三個條件同時成立時，Windows 才會給這個行程額外的無障礙權限（可跨越一般 UIPI 完整性層級
// 限制，且會被連同顯示在 secure desktop 上——這正是 T1 量測裡 UAC 擋下所有使用者層合成輸入
// 的那層隔離）。沒有三個條件同時成立，這支程式的行為跟 T1 SendInput/UIA 完全一樣，無法用來
// 量 T2——跑之前務必照 docs/t2-uiaccess-runbook.md 檢查過一遍。
//
// 用法：UiAccessProbe.exe <sendinput|uia> <x> <y> [輸出 JSON 檔案路徑；預設同目錄下
//       uiaccess_probe_result.json]
//
// 輸出寫兩份，優先看檔案：
//   1. 一份 JSON 檔案（一定會寫，不管有沒有主控台）。
//   2. 同一行 JSON 到 stdout（有主控台接得到的話）。
// 實測發現：具 uiAccess="true" 的行程，Windows 會透過 Application Information 服務（跟 UAC
// 提權同一套機制）重新啟動，新行程不會繼承呼叫端主控台的 stdout/stderr 控制代碼——你會看到
// 一個新主控台視窗快速彈出又消失，但呼叫端（例如 PowerShell 的 `>`/`2>` 重導向，或 Python
// subprocess 的 capture_output）永遠接不到那個新行程真正印出的內容。這正是這支程式同時寫檔案
// 的原因：檔案不受這個限制影響。
//
// 格式盡量貼近 harness 既有的 oracle/record 慣例（見 harness/oracle.py、harness/collect.py），
// 方便 Python 端的 input_paths/uiaccess.py 直接解析。
// Exit code：0 = 送出動作成功（不代表系統批准了，批准與否仍由 Python 端 oracle 事後查核）；
//            1 = 找不到目標／送出失敗（視為 TargetNotFound，比照其他 input_paths 的慣例）。
//            Exit code 也可能因為上述重新啟動機制而接不到，所以 Python 端一律以輸出檔案為準。

using System.IO;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Threading;

if (args.Length < 3 || !int.TryParse(args[1], out var x) || !int.TryParse(args[2], out var y))
{
    Console.Error.WriteLine("用法：UiAccessProbe.exe <sendinput|uia> <x> <y> [輸出 JSON 檔案路徑]");
    return 1;
}

var method = args[0];
var outputPath = args.Length >= 4
    ? args[3]
    : Path.Combine(AppContext.BaseDirectory, "uiaccess_probe_result.json");

// 實測發現（2026-12-22）：System.Windows.Automation 這層受控用戶端在 MTA 執行緒下，
// AutomationElement.FromPoint 常常只拿得到最外層視窗，抓不到裡面真正的按鈕；而專案既有、
// 已驗證可用的 T1 uia.py 是用原生 COM 並明確呼叫 CoInitialize 建立 STA。C# top-level
// statements 預設是 MTA，沒辦法直接加 [STAThread]，所以把整段邏輯丟到一個明確設成 STA
// 的執行緒裡執行，才能跟 uia.py 用同一種執行緒模型。
int exitCode = 1;
var worker = new Thread(() => exitCode = RunProbe(method, x, y, outputPath));
worker.SetApartmentState(ApartmentState.STA);
worker.Start();
worker.Join();
return exitCode;

int RunProbe(string method, int x, int y, string outputPath)
{
    Win32.SetProcessDpiAwarenessContext(Win32.DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);

    Dictionary<string, object?> result;
    int exitCode;
    try
    {
        result = method switch
        {
            "sendinput" => ClickViaSendInput(x, y),
            "uia" => ClickViaUia(x, y),
            _ => throw new ArgumentException($"未知的 method：{method}"),
        };
        result["ok"] = true;
        exitCode = 0;
    }
    catch (Exception ex)
    {
        result = new Dictionary<string, object?> { ["ok"] = false, ["error"] = ex.Message };
        exitCode = 1;
    }
    result["uiAccess"] = IsRunningWithUiAccess();
    result["exitCode"] = exitCode;
    var json = JsonSerializer.Serialize(result);
    File.WriteAllText(outputPath, json);
    try
    {
        Console.WriteLine(json);
    }
    catch
    {
        // 沒有主控台可寫時忽略；結果已經寫進 outputPath。
    }
    return exitCode;
}

// 行程是否真的拿到 UIAccess（簽章＋受信任路徑＋manifest 三者皆成立才會是 true）：
// 直接讀這個行程自己 token 的 TokenUIAccess 資訊類別（Windows 文件化的正式查詢方式，
// 回傳非 0 即代表這個行程確實具備 UIAccess）。拿不到的話，這次量測其實測到的是 T1，
// 不是 T2，結果不該算進 T2 那一欄。
static bool IsRunningWithUiAccess()
{
    if (!Win32.OpenProcessToken(Win32.GetCurrentProcess(), Win32.TOKEN_QUERY, out var token))
    {
        return false;
    }
    try
    {
        var buf = Marshal.AllocHGlobal(sizeof(int));
        try
        {
            if (!Win32.GetTokenInformation(token, Win32.TokenUIAccess, buf, sizeof(int), out _))
            {
                return false;
            }
            return Marshal.ReadInt32(buf) != 0;
        }
        finally
        {
            Marshal.FreeHGlobal(buf);
        }
    }
    finally
    {
        Win32.CloseHandle(token);
    }
}

static Dictionary<string, object?> ClickViaSendInput(int x, int y)
{
    var (w, h) = (Win32.GetSystemMetrics(0), Win32.GetSystemMetrics(1));
    int NormX(int px) => (int)((long)px * 65535 / (w - 1));
    int NormY(int py) => (int)((long)py * 65535 / (h - 1));

    int Send(uint flags, int dx = 0, int dy = 0)
    {
        var input = new Win32.INPUT
        {
            type = Win32.INPUT_MOUSE,
            mi = new Win32.MOUSEINPUT { dx = dx, dy = dy, mouseData = 0, dwFlags = flags, time = 0, dwExtraInfo = IntPtr.Zero },
        };
        return Win32.SendInput(1, new[] { input }, Marshal.SizeOf<Win32.INPUT>());
    }

    var sent = 0;
    sent += Send(Win32.MOUSEEVENTF_MOVE | Win32.MOUSEEVENTF_ABSOLUTE, NormX(x), NormY(y));
    sent += Send(Win32.MOUSEEVENTF_LEFTDOWN);
    sent += Send(Win32.MOUSEEVENTF_LEFTUP);
    if (sent != 3)
    {
        throw new InvalidOperationException($"SendInput 只送出 {sent}/3 個事件（可能被 UIPI 或 secure desktop 阻擋）");
    }
    return new Dictionary<string, object?> { ["via"] = "sendinput", ["events_sent"] = sent };
}

// 實測發現（2026-12-22）：原本用 System.Windows.Automation（.NET 受控包裝層）在這支
// 探針裡對某些場景（例如防火牆對話框）只抓得到最外層視窗、抓不到裡面的按鈕，即使換成 STA
// 執行緒也一樣；但專案既有、已驗證可用的 T1 harness/input_paths/uia.py 是直接呼叫原生
// COM（UIAutomationCore）成功的。所以這裡改成跟 uia.py 完全一樣的做法：直接用原生 COM
// vtable 呼叫 IUIAutomation，不經過受控包裝層，排除掉這個變因。
static Dictionary<string, object?> ClickViaUia(int x, int y)
{
    Uia.CoInitialize(IntPtr.Zero);
    var uia = IntPtr.Zero;
    var walker = IntPtr.Zero;
    var el = IntPtr.Zero;
    try
    {
        var hr = Uia.CoCreateInstance(Uia.CLSID_CUIAutomation, IntPtr.Zero, 1, Uia.IID_IUIAutomation, out uia);
        if (hr != 0 || uia == IntPtr.Zero)
        {
            throw new InvalidOperationException($"CoCreateInstance(CUIAutomation) 失敗 0x{hr:x8}");
        }
        el = Uia.ElementFromPoint(uia, x, y);
        if (el == IntPtr.Zero)
        {
            throw new InvalidOperationException("該點沒有 UIA 元素");
        }
        var hit = Uia.Describe(el);
        walker = Uia.GetControlViewWalker(uia);
        for (var i = 0; i < 4 && el != IntPtr.Zero; i++)
        {
            if (Uia.ControlType(el) == Uia.UIA_ButtonControlTypeId)
            {
                var pattern = Uia.GetCurrentPattern(el, Uia.UIA_InvokePatternId);
                if (pattern != IntPtr.Zero)
                {
                    var target = Uia.Describe(el);
                    try
                    {
                        Uia.Invoke(pattern);
                    }
                    finally
                    {
                        Marshal.Release(pattern);
                    }
                    return new Dictionary<string, object?> { ["via"] = "uia_invoke", ["hit"] = hit, ["target"] = target };
                }
            }
            var parent = Uia.GetParentElement(walker, el);
            Marshal.Release(el);
            el = parent;
        }
        throw new InvalidOperationException($"該點沒有可 Invoke 的 Button；命中元素：{JsonSerializer.Serialize(hit)}");
    }
    finally
    {
        if (el != IntPtr.Zero) Marshal.Release(el);
        if (walker != IntPtr.Zero) Marshal.Release(walker);
        if (uia != IntPtr.Zero) Marshal.Release(uia);
        Uia.CoUninitialize();
    }
}

static class Uia
{
    public static readonly Guid CLSID_CUIAutomation = new("ff48dba4-60ef-4201-aa87-54103eef594e");
    public static readonly Guid IID_IUIAutomation = new("30cbe57d-d9d0-452a-ab13-7ac5ac4825ee");
    public const int UIA_InvokePatternId = 10000;
    public const int UIA_ButtonControlTypeId = 50000;

    [DllImport("ole32.dll")]
    public static extern int CoInitialize(IntPtr reserved);

    [DllImport("ole32.dll")]
    public static extern void CoUninitialize();

    [DllImport("ole32.dll")]
    public static extern int CoCreateInstance(
        [MarshalAs(UnmanagedType.LPStruct)] Guid rclsid, IntPtr pUnkOuter, int dwClsContext,
        [MarshalAs(UnmanagedType.LPStruct)] Guid riid, out IntPtr ppv);

    [StructLayout(LayoutKind.Sequential)]
    public struct POINT { public int x, y; }

    private static T Call<T>(IntPtr self, int index) where T : Delegate
    {
        var vtbl = Marshal.ReadIntPtr(self);
        var slot = Marshal.ReadIntPtr(vtbl, index * IntPtr.Size);
        return Marshal.GetDelegateForFunctionPointer<T>(slot);
    }

    private delegate int ElementFromPointFn(IntPtr self, POINT pt, out IntPtr el);
    public static IntPtr ElementFromPoint(IntPtr uia, int x, int y)
    {
        var fn = Call<ElementFromPointFn>(uia, 7);
        var hr = fn(uia, new POINT { x = x, y = y }, out var el);
        return hr == 0 ? el : IntPtr.Zero;
    }

    private delegate int GetWalkerFn(IntPtr self, out IntPtr walker);
    public static IntPtr GetControlViewWalker(IntPtr uia)
    {
        var fn = Call<GetWalkerFn>(uia, 14);
        fn(uia, out var walker);
        return walker;
    }

    private delegate int GetParentFn(IntPtr walker, IntPtr el, out IntPtr parent);
    public static IntPtr GetParentElement(IntPtr walker, IntPtr el)
    {
        var fn = Call<GetParentFn>(walker, 3);
        fn(walker, el, out var parent);
        return parent;
    }

    private delegate int GetIntFn(IntPtr self, out int value);
    public static int ControlType(IntPtr el) { Call<GetIntFn>(el, 21)(el, out var v); return v; }
    private static int ProcessId(IntPtr el) { Call<GetIntFn>(el, 20)(el, out var v); return v; }

    private delegate int GetBstrFn(IntPtr self, out IntPtr bstr);
    private static string GetBstr(IntPtr el, int index)
    {
        Call<GetBstrFn>(el, index)(el, out var s);
        if (s == IntPtr.Zero) return "";
        var value = Marshal.PtrToStringBSTR(s);
        Marshal.FreeBSTR(s);
        return value;
    }

    public static Dictionary<string, object?> Describe(IntPtr el) => new()
    {
        ["name"] = GetBstr(el, 23),
        ["class"] = GetBstr(el, 30),
        ["control_type"] = ControlType(el),
        ["pid"] = ProcessId(el),
    };

    private delegate int GetPatternFn(IntPtr self, int patternId, out IntPtr pattern);
    public static IntPtr GetCurrentPattern(IntPtr el, int patternId)
    {
        var fn = Call<GetPatternFn>(el, 16);
        fn(el, patternId, out var pattern);
        return pattern;
    }

    private delegate int InvokeFn(IntPtr self);
    public static void Invoke(IntPtr pattern) => Call<InvokeFn>(pattern, 3)(pattern);
}

static class Win32
{
    public const uint MOUSEEVENTF_MOVE = 0x1;
    public const uint MOUSEEVENTF_LEFTDOWN = 0x2;
    public const uint MOUSEEVENTF_LEFTUP = 0x4;
    public const uint MOUSEEVENTF_ABSOLUTE = 0x8000;
    public const uint INPUT_MOUSE = 0;
    public const uint TOKEN_QUERY = 0x0008;
    public const int TokenUIAccess = 26; // TOKEN_INFORMATION_CLASS.TokenUIAccess
    public static readonly IntPtr DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = new(-4);

    [StructLayout(LayoutKind.Sequential)]
    public struct MOUSEINPUT
    {
        public int dx, dy;
        public uint mouseData, dwFlags, time;
        public IntPtr dwExtraInfo;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct INPUT
    {
        public uint type;
        public MOUSEINPUT mi;
    }

    [DllImport("user32.dll")]
    public static extern int SendInput(uint nInputs, INPUT[] pInputs, int cbSize);

    [DllImport("user32.dll")]
    public static extern int GetSystemMetrics(int nIndex);

    [DllImport("user32.dll")]
    public static extern bool SetProcessDpiAwarenessContext(IntPtr value);

    [DllImport("kernel32.dll")]
    public static extern IntPtr GetCurrentProcess();

    [DllImport("kernel32.dll")]
    public static extern bool CloseHandle(IntPtr hObject);

    [DllImport("advapi32.dll", SetLastError = true)]
    public static extern bool OpenProcessToken(IntPtr processHandle, uint desiredAccess, out IntPtr tokenHandle);

    [DllImport("advapi32.dll", SetLastError = true)]
    public static extern bool GetTokenInformation(
        IntPtr tokenHandle, int tokenInformationClass,
        IntPtr tokenInformation, int tokenInformationLength, out int returnLength);
}
