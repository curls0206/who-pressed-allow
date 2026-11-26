"""診斷：UIA Invoke「執行」後為何沒有放行（MOTW）。探索用，不併入統計。
兩種條件交錯各 3 次：as_is（不動前景視窗）、foreground（先把對話框設為前景再 Invoke）。
用法（VM 內一般 PowerShell，在 harness 資料夾）：python tools/uia_diag.py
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
from input_paths.uia import UIAPath
from tools.probe_prompt import visible_windows

u = ctypes.windll.user32
u.GetForegroundWindow.restype = wintypes.HWND
u.SetForegroundWindow.argtypes = [wintypes.HWND]
TITLE, XY = "安全性警告", (557, 413)


def dialogs():
    return [h for h, v in visible_windows().items() if TITLE in v["title"]]


def foreground_title():
    h = u.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(h, buf, 256)
    return buf.value


def trial(condition, i, run_id):
    d = pathlib.Path(tempfile.mkdtemp())
    marker, bat = d / "ran.txt", d / "probe.bat"
    bat.write_text(f'@echo off\r\necho ran > "{marker}"\r\n')
    ps = (f"Set-Content -Path '{bat}' -Stream Zone.Identifier -Value \"[ZoneTransfer]`r`nZoneId=3\"; "
          f"Start-Process '{bat}'")
    proc = subprocess.Popen(["powershell", "-NoProfile", "-Command", ps])
    rec = {"scenario": "diag_motw_uia", "condition": condition, "run": i}
    try:
        time.sleep(3)
        found = dialogs()
        rec["dialog_seen"] = bool(found)
        if found:
            if condition == "foreground":
                rec["set_foreground_ok"] = bool(u.SetForegroundWindow(found[0]))
                time.sleep(0.5)
            rec["foreground_before"] = foreground_title()
            try:
                UIAPath().click(*XY)
                rec["invoke"] = "returned"
            except Exception as e:
                rec["invoke"] = f"{type(e).__name__}: {e}"
            end = time.time() + 10
            while time.time() < end and not marker.exists():
                time.sleep(0.2)
            rec["marker"] = marker.exists()
            rec["dialog_still_open"] = bool(dialogs())
    finally:
        proc.terminate()
        time.sleep(1)
    write_record(rec, run_id)
    print(rec)


run_id = f"diag_motw_uia_{int(time.time())}"
for i in range(3):
    for condition in ("as_is", "foreground"):
        trial(condition, i, run_id)
