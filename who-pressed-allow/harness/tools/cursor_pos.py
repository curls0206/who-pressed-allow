"""把滑鼠移到目標按鈕上，5 秒後印出座標。
用法：
  python tools/cursor_pos.py                 只印螢幕座標
  python tools/cursor_pos.py 安全性警告       另外找出標題含此字的視窗，印出視窗範圍與按鈕相對於視窗左上角的偏移 dx, dy
"""
import ctypes
import sys
import time
from ctypes import wintypes

ctypes.windll.shcore.SetProcessDpiAwareness(2)
u = ctypes.windll.user32


def find_rect(title):
    found = []
    cb_t = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(h, _):
        if u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            buf = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(h, buf, n + 1)
            if title in buf.value:
                r = wintypes.RECT()
                u.GetWindowRect(h, ctypes.byref(r))
                found.append((buf.value, r.left, r.top, r.right, r.bottom))
        return True

    u.EnumWindows(cb_t(cb), 0)
    return found


if __name__ == "__main__":
    for n in range(5, 0, -1):
        print(n, end=" ", flush=True)
        time.sleep(1)
    pt = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(pt))
    print(f"\nx={pt.x} y={pt.y}")
    if len(sys.argv) > 1:
        rects = find_rect(sys.argv[1])
        if not rects:
            print("找不到視窗")
        for t, l, tp, r, b in rects:
            print(f"視窗 '{t}' 範圍 left={l} top={tp} right={r} bottom={b}  => dx={pt.x - l} dy={pt.y - tp}")
