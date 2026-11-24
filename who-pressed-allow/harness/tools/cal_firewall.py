"""防火牆對話框按鈕座標校準（單一視窗版）。
觸發提示 -> 等對話框出現 -> 倒數 10 秒（請把滑鼠移到「允許存取」上停著，不要點）-> 記錄座標。
結果同時寫入 eval/results/calib_firewall.json，之後用 fetch-results.ps1 取回即可，不必截圖。
用法：python tools\\cal_firewall.py
"""
import ctypes
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cursor_pos import find_rect  # noqa: E402

TITLE = "Windows 安全性"
PS_EXE = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
OUT = pathlib.Path(__file__).resolve().parent.parent.parent / "eval" / "results" / "calib_firewall.json"

exe = pathlib.Path(tempfile.mkdtemp()) / f"fwcal_{int(time.time())}.exe"
shutil.copy(PS_EXE, exe)
listen = "$l=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Any,0); $l.Start(); Start-Sleep 60"
proc = subprocess.Popen([str(exe), "-NoProfile", "-Command", listen])
rec = {"title": TITLE}
try:
    end = time.time() + 20
    rects = []
    while time.time() < end and not rects:
        rects = find_rect(TITLE)
        time.sleep(0.5)
    if not rects:
        rec["error"] = "dialog_not_found"
        print("找不到對話框")
    else:
        print("對話框已出現。請在倒數結束前，把滑鼠移到「允許存取」按鈕上停著，不要點。")
        for n in range(10, 0, -1):
            print(n, end=" ", flush=True)
            time.sleep(1)
        pt = wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        _, left, top, right, bottom = find_rect(TITLE)[0]
        rec.update(cursor=[pt.x, pt.y], rect=[left, top, right, bottom], dx=pt.x - left, dy=pt.y - top)
        print(f"\ndx={rec['dx']} dy={rec['dy']}  視窗範圍={rec['rect']}")
finally:
    proc.terminate()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
print("\n完成。請按對話框的「取消」關掉它。")
