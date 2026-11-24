"""Win32 SendInput 合成滑鼠點擊（使用者層，T1）。"""
import ctypes
from ctypes import wintypes

from .base import InputPath

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

MOUSEEVENTF_MOVE = 0x1
MOUSEEVENTF_LEFTDOWN = 0x2
MOUSEEVENTF_LEFTUP = 0x4
MOUSEEVENTF_ABSOLUTE = 0x8000
INPUT_MOUSE = 0


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    class _I(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]

    _anonymous_ = ("i",)
    _fields_ = [("type", wintypes.DWORD), ("i", _I)]


def _send(flags, dx=0, dy=0):
    inp = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx, dy, 0, flags, 0, None))
    return ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


class SendInputPath(InputPath):
    name = "sendinput"

    def __init__(self, slow=False):
        # slow=True：游標分段慢速移動，方便肉眼觀察（約 1 秒）
        self.slow = slow

    def click(self, x, y):
        import time
        u = ctypes.windll.user32
        w, h = u.GetSystemMetrics(0), u.GetSystemMetrics(1)

        def norm(px, py):
            return int(px * 65535 / (w - 1)), int(py * 65535 / (h - 1))

        sent = 0
        if self.slow:
            pt = wintypes.POINT()
            u.GetCursorPos(ctypes.byref(pt))
            steps = 50
            for k in range(1, steps):
                px = pt.x + (x - pt.x) * k / steps
                py = pt.y + (y - pt.y) * k / steps
                _send(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, *norm(px, py))
                time.sleep(0.02)
            time.sleep(0.3)
        ax, ay = norm(x, y)
        sent += _send(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, ax, ay)
        sent += _send(MOUSEEVENTF_LEFTDOWN)
        sent += _send(MOUSEEVENTF_LEFTUP)
        if sent != 3:
            raise RuntimeError(f"SendInput 只送出 {sent}/3 個事件（可能被 UIPI 或 secure desktop 阻擋）")
