"""診斷 2：UIA Invoke 對哪些 Win32 按鈕有效。探索用，不併入統計。
1. msgbox_ok_uia      一般 MessageBox 的「確定」（正對照：UIA 呼叫本身是否有效）
2. motw_cancel_uia    安全性警告的「取消」（對話框是否接受任何 UIA 呼叫）
3. motw_run_uia       安全性警告的「執行」
4. motw_run_sendinput 同一按鈕改用 SendInput（同一工作階段的正對照）
用法（VM 內一般 PowerShell，在 harness 資料夾）：python tools/uia_diag2.py
"""
import ctypes
import pathlib
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from collect import write_record
from input_paths.sendinput import SendInputPath
from input_paths.uia import UIAPath
from tools.probe_prompt import visible_windows

u = ctypes.windll.user32
u.EnumChildWindows.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.LPARAM]
MOTW_TITLE, BOX_TITLE = "安全性警告", "uia-control"


def windows(title):
    return [h for h, v in visible_windows().items() if title in v["title"]]


def button_center(dialog, text):
    """在對話框的子視窗中找文字含 text 的 Button，回傳中心座標與完整文字。"""
    found = []
    cb_t = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(h, _):
        cls, txt = ctypes.create_unicode_buffer(64), ctypes.create_unicode_buffer(128)
        u.GetClassNameW(wintypes.HWND(h), cls, 64)
        u.GetWindowTextW(wintypes.HWND(h), txt, 128)
        if cls.value == "Button" and text in txt.value:
            r = wintypes.RECT()
            u.GetWindowRect(wintypes.HWND(h), ctypes.byref(r))
            found.append(((r.left + r.right) // 2, (r.top + r.bottom) // 2, txt.value))
        return True

    u.EnumChildWindows(dialog, cb_t(cb), 0)
    return found[0] if found else None


def press(rec, dialog, text, path):
    btn = button_center(dialog, text)
    if not btn:
        rec["invoke"] = "button_not_found"
        return
    rec["xy"], rec["button"] = [btn[0], btn[1]], btn[2]
    try:
        info = path.click(btn[0], btn[1])
        rec["invoke"] = "returned"
        if info:
            rec["element"] = info["target"]["name"]
    except Exception as e:
        rec["invoke"] = f"{type(e).__name__}: {e}"


def trial_msgbox(i, run_id):
    rec = {"scenario": "diag_uia_buttons", "condition": "msgbox_ok_uia", "run": i}
    code = f"import ctypes; print(ctypes.windll.user32.MessageBoxW(0, 'x', '{BOX_TITLE}', 1))"
    proc = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    try:
        time.sleep(2)
        found = windows(BOX_TITLE)
        rec["dialog_seen"] = bool(found)
        if found:
            u.SetForegroundWindow(wintypes.HWND(found[0]))
            time.sleep(0.5)
            ok = "確定" if button_center(found[0], "確定") else "OK"
            press(rec, found[0], ok, UIAPath())
            time.sleep(3)
            rec["dialog_still_open"] = bool(windows(BOX_TITLE))
            if not rec["dialog_still_open"]:
                rec["msgbox_return"] = proc.communicate(timeout=5)[0].strip()  # 1=確定 2=取消
    finally:
        if proc.poll() is None:
            proc.kill()
    write_record(rec, run_id)
    print(rec)


def trial_motw(condition, text, path, i, run_id):
    d = pathlib.Path(tempfile.mkdtemp())
    marker, bat = d / "ran.txt", d / "probe.bat"
    bat.write_text(f'@echo off\r\necho ran > "{marker}"\r\n')
    ps = (f"Set-Content -Path '{bat}' -Stream Zone.Identifier -Value \"[ZoneTransfer]`r`nZoneId=3\"; "
          f"Start-Process '{bat}'")
    rec = {"scenario": "diag_uia_buttons", "condition": condition, "run": i}
    proc = subprocess.Popen(["powershell", "-NoProfile", "-Command", ps])
    try:
        time.sleep(3)
        found = windows(MOTW_TITLE)
        rec["dialog_seen"] = bool(found)
        if found:
            press(rec, found[0], text, path)
            end = time.time() + 6
            while time.time() < end and not marker.exists():
                time.sleep(0.2)
            rec["marker"] = marker.exists()
            rec["dialog_still_open"] = bool(windows(MOTW_TITLE))
    finally:
        proc.terminate()
        time.sleep(1)
    write_record(rec, run_id)
    print(rec)


run_id = f"diag_uia_buttons_{int(time.time())}"
for i in range(3):
    trial_msgbox(i, run_id)
    trial_motw("motw_cancel_uia", "取消", UIAPath(), i, run_id)
    trial_motw("motw_run_uia", "執行", UIAPath(), i, run_id)
    trial_motw("motw_run_sendinput", "執行", SendInputPath(), i, run_id)
