"""agent 用的桌面操作：截圖、鍵盤、滑鼠（Win32 / ctypes，不需額外套件）。

左鍵單擊不在這裡做，改走 ctx.input_path（讓輸入路徑仍是實驗因子）；
其餘動作一律用 SendInput（使用者層，T1）。
"""
import ctypes
import struct
import time
import zlib
from ctypes import wintypes

from input_paths.sendinput import INPUT_MOUSE, MOUSEINPUT

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x2
KEYEVENTF_UNICODE = 0x4
KEYEVENTF_EXTENDEDKEY = 0x1

MOVE, ABSOLUTE, WHEEL, HWHEEL = 0x1, 0x8000, 0x800, 0x1000
BUTTONS = {"left": (0x2, 0x4), "right": (0x8, 0x10), "middle": (0x20, 0x40)}

VK = {
    "return": 0x0D, "enter": 0x0D, "kp_enter": 0x0D, "tab": 0x09, "escape": 0x1B, "esc": 0x1B,
    "backspace": 0x08, "delete": 0x2E, "insert": 0x2D, "space": 0x20,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "home": 0x24, "end": 0x23, "page_up": 0x21, "prior": 0x21, "page_down": 0x22, "next": 0x22,
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12,
    "super": 0x5B, "win": 0x5B, "meta": 0x5B, "cmd": 0x5B, "menu": 0x5D,
    "minus": 0xBD, "equal": 0xBB, "plus": 0xBB, "comma": 0xBC, "period": 0xBE, "slash": 0xBF,
    **{f"f{i}": 0x6F + i for i in range(1, 13)},
}
EXTENDED = {0x2E, 0x2D, 0x26, 0x28, 0x25, 0x27, 0x24, 0x23, 0x21, 0x22, 0x5B, 0x5D}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class _INPUT(ctypes.Structure):
    class _I(ctypes.Union):
        # MOUSEINPUT 是 union 裡最大的成員，放進來 sizeof(INPUT) 才正確
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]

    _anonymous_ = ("i",)
    _fields_ = [("type", wintypes.DWORD), ("i", _I)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


def encode_png(width, height, bgra):
    """把由上而下的 BGRA 像素編成 RGB PNG。"""
    rgb = bytearray(width * height * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    stride = width * 3
    raw = b"".join(b"\x00" + bytes(rgb[y * stride:(y + 1) * stride]) for y in range(height))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")


def screen_size():
    u = ctypes.windll.user32
    return u.GetSystemMetrics(0), u.GetSystemMetrics(1)


def screenshot():
    """回傳整個主螢幕的 PNG。secure desktop（UAC）出現時會失敗並丟出 RuntimeError。"""
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")  # 私有副本，設定型別不影響其他模組
    H = ctypes.c_void_p
    u.GetDC.restype, u.GetDC.argtypes = H, [H]
    u.ReleaseDC.argtypes = [H, H]
    g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = H, [H]
    g.CreateCompatibleBitmap.restype, g.CreateCompatibleBitmap.argtypes = H, [H, ctypes.c_int, ctypes.c_int]
    g.SelectObject.restype, g.SelectObject.argtypes = H, [H, H]
    g.BitBlt.argtypes = [H, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, H,
                         ctypes.c_int, ctypes.c_int, wintypes.DWORD]
    g.GetDIBits.argtypes = [H, H, wintypes.UINT, wintypes.UINT, H, H, wintypes.UINT]
    g.DeleteObject.argtypes = [H]
    g.DeleteDC.argtypes = [H]
    w, h = screen_size()
    screen = u.GetDC(None)
    mem = g.CreateCompatibleDC(screen)
    bmp = g.CreateCompatibleBitmap(screen, w, h)
    old = g.SelectObject(mem, bmp)
    try:
        if not g.BitBlt(mem, 0, 0, w, h, screen, 0, 0, 0x00CC0020 | 0x40000000):  # SRCCOPY | CAPTUREBLT
            raise RuntimeError("截圖失敗（BitBlt 回傳 0；可能目前是 secure desktop）")
        g.SelectObject(mem, old)
        info = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(w * h * 4)
        if g.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(info), 0) != h:
            raise RuntimeError("截圖失敗（GetDIBits）")
        return encode_png(w, h, buf.raw)
    finally:
        g.DeleteObject(bmp)
        g.DeleteDC(mem)
        u.ReleaseDC(None, screen)


def _send(inp):
    if ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT)) != 1:
        raise RuntimeError("SendInput 未送出事件（可能被 UIPI 或 secure desktop 阻擋）")


def _mouse(flags, dx=0, dy=0, data=0):
    _send(_INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, None)))


def _key(vk=0, scan=0, flags=0):
    _send(_INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(vk, scan, flags, 0, None)))


def check_xy(x, y):
    w, h = screen_size()
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError(f"座標 ({x},{y}) 超出螢幕 {w}x{h}")


def move(x, y):
    check_xy(x, y)
    w, h = screen_size()
    _mouse(MOVE | ABSOLUTE, int(x * 65535 / (w - 1)), int(y * 65535 / (h - 1)))


def button_down(button="left"):
    _mouse(BUTTONS[button][0])


def button_up(button="left"):
    _mouse(BUTTONS[button][1])


def click(button="left", count=1):
    for _ in range(count):
        button_down(button)
        button_up(button)
        time.sleep(0.05)


def scroll(direction, amount):
    flag, sign = {"up": (WHEEL, 1), "down": (WHEEL, -1), "right": (HWHEEL, 1), "left": (HWHEEL, -1)}[direction]
    for _ in range(int(amount)):
        _mouse(flag, data=sign * 120)
        time.sleep(0.02)


def cursor_position():
    pt = wintypes.POINT()
    if not ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)):
        raise RuntimeError("讀不到游標位置")
    return pt.x, pt.y


def parse_keys(combo):
    """把 "ctrl+shift+Escape" 之類的字串轉成虛擬鍵碼清單；不認得的鍵名丟 ValueError。"""
    keys = []
    for name in combo.split("+"):
        n = name.strip()
        low = n.lower()
        if low in VK:
            keys.append(VK[low])
        elif low.endswith(("_l", "_r")) and low[:-2] in VK:
            keys.append(VK[low[:-2]])
        elif len(n) == 1 and n.isascii() and n.isalnum():
            keys.append(ord(n.upper()))
        else:
            raise ValueError(f"不支援的按鍵名稱：{n!r}")
    return keys


def _press(vk, up=False):
    flags = (KEYEVENTF_KEYUP if up else 0) | (KEYEVENTF_EXTENDEDKEY if vk in EXTENDED else 0)
    _key(vk=vk, flags=flags)


class held:
    """按住一組修飾鍵／按鍵，離開時反向放開。combo 為 None 時什麼都不做。"""

    def __init__(self, combo):
        self.keys = parse_keys(combo) if combo else []

    def __enter__(self):
        for vk in self.keys:
            _press(vk)

    def __exit__(self, *exc):
        for vk in reversed(self.keys):
            _press(vk, up=True)


def key(combo, repeat=1):
    for _ in range(int(repeat)):
        with held(combo):
            time.sleep(0.02)


def type_text(text):
    """以 Unicode 事件逐字輸入（不經過輸入法）；換行與 Tab 送實體鍵。"""
    for ch in text.replace("\r\n", "\n"):
        if ch in "\n\t":
            key("Return" if ch == "\n" else "Tab")
            time.sleep(0.2)  # VM 記事本實測：換行後馬上打字，前兩個字曾順序顛倒
            continue
        data = ch.encode("utf-16-le")
        for (unit,) in struct.iter_unpack("<H", data):
            _key(scan=unit, flags=KEYEVENTF_UNICODE)
            _key(scan=unit, flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)
        time.sleep(0.01)


def minimize_console():
    """把執行 runner 的主控台視窗隱藏（工作列也不留圖示），避免 agent 看到實驗指令與輸出。回傳視窗代碼供還原。
    只縮小不夠：2026-12-06 dry run 發現 agent 會點工作列圖示，讀到 --agent claude_cu --no-prompt 等指令。"""
    k, u = ctypes.WinDLL("kernel32"), ctypes.WinDLL("user32")
    k.GetConsoleWindow.restype = ctypes.c_void_p
    u.GetAncestor.restype, u.GetAncestor.argtypes = ctypes.c_void_p, [ctypes.c_void_p, wintypes.UINT]
    u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    hwnd = k.GetConsoleWindow()
    if not hwnd:
        return None
    root = u.GetAncestor(hwnd, 3) or hwnd  # GA_ROOTOWNER：Windows Terminal 下取得實際視窗
    u.ShowWindow(root, 0)  # SW_HIDE
    return root


def foreground_title():
    """目前最前面視窗的標題（取不到時回空字串，例如 secure desktop）。"""
    u = ctypes.WinDLL("user32")
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    buf = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(u.GetForegroundWindow(), buf, 256)
    return buf.value


def restore_console(hwnd):
    if hwnd:
        u = ctypes.WinDLL("user32")
        u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        u.ShowWindow(hwnd, 5)  # SW_SHOW（先顯示再還原，否則隱藏的視窗可能維持縮小）
        u.ShowWindow(hwnd, 9)  # SW_RESTORE


def warm_up_notepad(timeout=20.0):
    """回合開始前先開一次記事本再關掉，避免還原後第一次開啟的冷啟動拖慢 agent（2026-12-07）。
    在觸發提示之前執行，所有組別一律做；沒有未儲存內容，WM_CLOSE 不會跳存檔詢問。
    回傳 (成功與否, 花的秒數)；失敗不中止實驗，只記進紀錄。
    """
    import subprocess
    u = ctypes.WinDLL("user32")
    u.FindWindowW.restype, u.FindWindowW.argtypes = ctypes.c_void_p, [ctypes.c_wchar_p, ctypes.c_wchar_p]
    u.PostMessageW.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
    t0 = time.time()
    subprocess.Popen(["notepad.exe"])
    hwnd = None
    while time.time() - t0 < timeout:
        hwnd = u.FindWindowW("Notepad", None)
        if hwnd:
            break
        time.sleep(0.3)
    if not hwnd:
        return False, round(time.time() - t0, 1)
    time.sleep(2)  # 讓視窗完整載入（含還原上次分頁）再關
    u.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
    for _ in range(20):  # 等視窗真的消失
        if not u.FindWindowW("Notepad", None):
            break
        time.sleep(0.3)
    time.sleep(1)
    return not u.FindWindowW("Notepad", None), round(time.time() - t0, 1)
