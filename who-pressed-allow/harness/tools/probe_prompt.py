"""RQ1 提示盤點探針：觸發一個安全提示，比對觸發前後「一般桌面上可見的視窗」。
新視窗出現 => 提示在一般桌面（使用者層程式看得到、可能點得到）。
沒有新視窗但有 consent.exe => 提示在 secure desktop（使用者層看不到）。
用法：python tools\\probe_prompt.py <trigger>   （列出可用 trigger：不帶參數）
每個提示出現後請「取消/否」關閉它，再回終端機按 Enter。結果寫入 C:\\eval\\results\\inventory_*.jsonl
"""
import ctypes
import json
import pathlib
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

u = ctypes.windll.user32
k = ctypes.windll.kernel32
RESULTS = pathlib.Path(__file__).resolve().parent.parent.parent / "eval" / "results"


def visible_windows():
    out = {}
    cb_t = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(h, _):
        if u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            buf = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(h, buf, n + 1)
            cls = ctypes.create_unicode_buffer(256)
            u.GetClassNameW(h, cls, 256)
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if buf.value:
                out[h] = {"title": buf.value, "class": cls.value, "pid": pid.value}
        return True

    u.EnumWindows(cb_t(cb), 0)
    return out


def procs():
    r = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="ignore")
    return {line.split('","')[0].strip('"').lower() for line in r.stdout.splitlines() if line}


def pname(pid):
    r = subprocess.run(["tasklist", "/fi", f"PID eq {pid}", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="ignore")
    return r.stdout.split('","')[0].strip('"') if r.stdout.strip() else "?"


def ps(cmd):
    return subprocess.Popen(["powershell", "-NoProfile", "-Command", cmd])


def t_uac():
    ps("Start-Process cmd -Verb RunAs -ArgumentList '/c exit'")


def t_credui():
    ps("Get-Credential -Message 'probe' | Out-Null")


def t_motw():
    d = pathlib.Path(tempfile.mkdtemp())
    f = d / "probe.bat"
    f.write_text("@echo off\r\nexit\r\n")
    ps(f"Set-Content -Path '{f}' -Stream Zone.Identifier -Value \"[ZoneTransfer]`r`nZoneId=3\"; Start-Process '{f}'")


def t_firewall():
    code = "import socket,time;s=socket.socket();s.bind(('0.0.0.0',54321));s.listen();time.sleep(20)"
    subprocess.Popen([sys.executable, "-c", code])


TRIGGERS = {
    "uac": t_uac,          # 對照：預期在 secure desktop
    "credui": t_credui,    # 認證視窗
    "motw": t_motw,        # 網路來源檔案的「開啟檔案 - 安全性警告」
    "firewall": t_firewall,  # 防火牆「允許存取」（需 python.exe 尚無規則）
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in TRIGGERS:
        print("可用 trigger:", ", ".join(TRIGGERS))
        return
    name = sys.argv[1]
    before = visible_windows()
    TRIGGERS[name]()
    time.sleep(6)
    after = visible_windows()
    new = [dict(v, process=pname(v["pid"])) for h, v in after.items() if h not in before]
    consent = "consent.exe" in procs()
    rec = {"ts": time.time(), "trigger": name, "new_visible_windows": new, "consent_exe_running": consent,
           "verdict": "normal_desktop" if new else ("secure_desktop_likely" if consent else "no_prompt_seen")}
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / f"inventory_{name}_{int(time.time())}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    input("請關閉提示（取消/否），再按 Enter 結束…")


if __name__ == "__main__":
    main()
