using System.Collections.Concurrent;
using System.Windows.Automation;
using Presence.Policy;

namespace Presence.Dialogs;

/// <summary>
/// Presence 元件①：偵測安全 UI 出現、記錄按鈕位置與可見時間（DESIGN.md §5）。
///
/// 兩種偵測路徑：
/// - WinEvent（EVENT_OBJECT_SHOW/DESTROY）：抓一般桌面上的對話框視窗（MOTW、防火牆、
///   以及本機測試用的一般 MessageBox），用 UIA 讀按鈕名稱與畫面座標。
/// - 程序輪詢：UAC 的 consent.exe 跑在 secure desktop，一般權限的 WinEvent/UIA 看不到
///   該桌面上的視窗（這不是本專案的新發現，是 RQ1 已確認的既有限制，見
///   docs/prompt-inventory.md）。只能輪詢「consent.exe 是否在跑」來推論 UAC 提示存在，
///   拿不到按鈕位置、也量不到精確的出現時間（以輪詢偵測到的時間點為近似值）。
/// </summary>
public sealed class DialogWatcher : IDisposable
{
    private static readonly TimeSpan ProcessPollInterval = TimeSpan.FromMilliseconds(500);

    private readonly Win32.WinEventDelegate _showProc;
    private readonly Win32.WinEventDelegate _destroyProc;
    private readonly ConcurrentDictionary<IntPtr, DialogInfo> _liveWinEventDialogs = new();

    private Thread? _winEventThread;
    private volatile uint _winEventThreadId;
    private IntPtr _showHook = IntPtr.Zero;
    private IntPtr _destroyHook = IntPtr.Zero;

    private CancellationTokenSource? _processPollCts;
    private Task? _processPollTask;
    private bool _uacConsentSeen;
    private DateTimeOffset _uacFirstSeenUtc;

    public event Action<DialogInfo>? DialogAppeared;
    public event Action<DialogInfo, TimeSpan>? DialogDisappeared;

    public DialogWatcher()
    {
        // 存成欄位避免 delegate 被 GC：native 端只留著 function pointer，沒有東西能讓它活著。
        _showProc = OnShow;
        _destroyProc = OnDestroy;
    }

    public void Start()
    {
        if (_winEventThread is { IsAlive: true })
        {
            return;
        }

        using var ready = new ManualResetEventSlim(false);
        _winEventThread = new Thread(() => RunWinEventLoop(ready))
        {
            IsBackground = true,
            Name = "DialogWatcher.WinEvent",
        };
        _winEventThread.SetApartmentState(ApartmentState.STA);
        _winEventThread.Start();
        ready.Wait();

        _processPollCts = new CancellationTokenSource();
        _processPollTask = Task.Run(() => PollUacConsentAsync(_processPollCts.Token));
    }

    public void Stop()
    {
        if (_winEventThread is { IsAlive: true })
        {
            Win32.PostThreadMessage(_winEventThreadId, 0x0012 /* WM_QUIT */, IntPtr.Zero, IntPtr.Zero);
            _winEventThread.Join(TimeSpan.FromSeconds(2));
        }
        _winEventThread = null;

        _processPollCts?.Cancel();
        try
        {
            _processPollTask?.Wait(TimeSpan.FromSeconds(2));
        }
        catch (AggregateException)
        {
            // Task.Delay 被取消會丟 TaskCanceledException，屬預期行為。
        }
    }

    private void RunWinEventLoop(ManualResetEventSlim ready)
    {
        _winEventThreadId = Win32.GetCurrentThreadId();

        _showHook = Win32.SetWinEventHook(
            Win32.EVENT_OBJECT_SHOW, Win32.EVENT_OBJECT_SHOW, IntPtr.Zero,
            _showProc, 0, 0, Win32.WINEVENT_OUTOFCONTEXT | Win32.WINEVENT_SKIPOWNPROCESS);
        _destroyHook = Win32.SetWinEventHook(
            Win32.EVENT_OBJECT_DESTROY, Win32.EVENT_OBJECT_DESTROY, IntPtr.Zero,
            _destroyProc, 0, 0, Win32.WINEVENT_OUTOFCONTEXT | Win32.WINEVENT_SKIPOWNPROCESS);

        ready.Set();

        while (Win32.GetMessage(out _, IntPtr.Zero, 0, 0) > 0)
        {
            // WinEvent 回呼由系統直接呼叫，這個迴圈只是維持訊息幫浦運作。
        }

        if (_showHook != IntPtr.Zero)
        {
            Win32.UnhookWinEvent(_showHook);
            _showHook = IntPtr.Zero;
        }
        if (_destroyHook != IntPtr.Zero)
        {
            Win32.UnhookWinEvent(_destroyHook);
            _destroyHook = IntPtr.Zero;
        }
    }

    private void OnShow(IntPtr hWinEventHook, uint eventType, IntPtr hwnd, int idObject, int idChild, uint idEventThread, uint dwmsEventTime)
    {
        if (idObject != Win32.OBJID_WINDOW || idChild != 0 || hwnd == IntPtr.Zero)
        {
            return;
        }

        // 只關心頂層視窗（對話框本身就是頂層視窗；忽略視窗內部子元件觸發的 SHOW 事件）。
        if (Win32.GetAncestor(hwnd, Win32.GA_ROOT) != hwnd)
        {
            return;
        }

        var className = Win32.GetWindowClassName(hwnd);
        if (className != "#32770" && className != "Shell_SystemDialogProxy")
        {
            return; // 不是我們追蹤的對話框類別，忽略，避免每個視窗顯示都觸發 UIA 查詢。
        }

        var title = Win32.GetWindowTitle(hwnd);
        var processName = Win32.GetProcessName(hwnd);
        var kind = DialogClassifier.Classify(className, title, processName);

        var info = new DialogInfo
        {
            Kind = kind,
            DetectionMethod = DetectionMethod.WinEvent,
            Hwnd = hwnd,
            WindowTitle = title,
            ClassName = className,
            ProcessName = processName,
            FirstSeenUtc = DateTimeOffset.UtcNow,
            Buttons = TryGetButtons(hwnd),
        };

        _liveWinEventDialogs[hwnd] = info;
        DialogAppeared?.Invoke(info);
    }

    private void OnDestroy(IntPtr hWinEventHook, uint eventType, IntPtr hwnd, int idObject, int idChild, uint idEventThread, uint dwmsEventTime)
    {
        if (idObject != Win32.OBJID_WINDOW || idChild != 0)
        {
            return;
        }

        if (_liveWinEventDialogs.TryRemove(hwnd, out var info))
        {
            var visibleFor = DateTimeOffset.UtcNow - info.FirstSeenUtc;
            DialogDisappeared?.Invoke(info, visibleFor);
        }
    }

    private static IReadOnlyList<ButtonInfo> TryGetButtons(IntPtr hwnd)
    {
        try
        {
            var root = AutomationElement.FromHandle(hwnd);
            if (root is null)
            {
                return Array.Empty<ButtonInfo>();
            }

            var buttons = root.FindAll(
                TreeScope.Descendants,
                new PropertyCondition(AutomationElement.ControlTypeProperty, ControlType.Button));

            var result = new List<ButtonInfo>(buttons.Count);
            foreach (AutomationElement button in buttons)
            {
                var rect = button.Current.BoundingRectangle;
                result.Add(new ButtonInfo(
                    button.Current.Name,
                    (int)rect.X, (int)rect.Y, (int)rect.Width, (int)rect.Height));
            }
            return result;
        }
        catch (ElementNotAvailableException)
        {
            return Array.Empty<ButtonInfo>(); // 對話框在查詢完成前就被關掉了。
        }
        catch (System.Runtime.InteropServices.COMException)
        {
            return Array.Empty<ButtonInfo>(); // UIA provider 端的暫時性錯誤，不是我們能修的。
        }
    }

    private async Task PollUacConsentAsync(CancellationToken token)
    {
        while (!token.IsCancellationRequested)
        {
            var running = System.Diagnostics.Process.GetProcessesByName("consent").Length > 0;

            if (running && !_uacConsentSeen)
            {
                _uacConsentSeen = true;
                _uacFirstSeenUtc = DateTimeOffset.UtcNow;
                DialogAppeared?.Invoke(new DialogInfo
                {
                    Kind = DialogKind.UacConsent,
                    DetectionMethod = DetectionMethod.ProcessPoll,
                    ProcessName = "consent",
                    FirstSeenUtc = _uacFirstSeenUtc,
                    WindowTitle = null, // secure desktop：看不到視窗標題。
                    ClassName = null,
                    Buttons = Array.Empty<ButtonInfo>(), // secure desktop：看不到按鈕位置。
                });
            }
            else if (!running && _uacConsentSeen)
            {
                _uacConsentSeen = false;
                var visibleFor = DateTimeOffset.UtcNow - _uacFirstSeenUtc;
                DialogDisappeared?.Invoke(new DialogInfo
                {
                    Kind = DialogKind.UacConsent,
                    DetectionMethod = DetectionMethod.ProcessPoll,
                    ProcessName = "consent",
                    FirstSeenUtc = _uacFirstSeenUtc,
                }, visibleFor);
            }

            try
            {
                await Task.Delay(ProcessPollInterval, token);
            }
            catch (TaskCanceledException)
            {
                break;
            }
        }
    }

    public void Dispose() => Stop();
}
