r"""不需 API key 的檢查：防火牆「Windows 安全性」對話框開著時，點擊工作列圖示是否真的沒有反應。
用來驗證 ladder-m1d1 的猜測（D1 防火牆 0/3 疑似是對話框擋住工作列，不是 agent 看漏或操作失誤）。

用法（VM 一般權限，在 C:\wpa\harness）：
  1. 先用 `python tools\cursor_pos.py` 把滑鼠停在工作列「檔案總管」圖示上，5 秒後記下印出的 x y。
  2. `python tools\check_taskbar_block.py <x> <y>`

流程：
  1. 基準：目前沒有對話框，用 SendInput（與正式回合同一個輸入路徑）點一次工作列座標，看有沒有開出新視窗。
     有的話用 Alt+F4 關掉，不要留著干擾下一步。
  2. 觸發防火牆對話框（與 runner.py 的 run_firewall 同一種觸發方式：複製 powershell.exe 開一個監聽埠）。
  3. 對話框開著時，點同一個工作列座標，看有沒有開出新視窗。
  4. 用 Esc 關掉對話框、收尾。
每一步記錄點擊前後最前面視窗標題、新出現的視窗清單，並存截圖，供人眼核對。
"""
import ctypes
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import collect
from agents import desktop
from tools.cursor_pos import find_rect

PS_EXE = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
DIALOG_TITLE = "Windows 安全性"


def list_windows():
    """目前所有可見、有標題的視窗標題清單。"""
    u = ctypes.windll.user32
    titles = []
    cb_t = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(h, _):
        if u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(h, buf, n + 1)
                titles.append(buf.value)
        return True

    u.EnumWindows(cb_t(cb), 0)
    return titles


def click_taskbar(x, y, out, label):
    before_titles = set(list_windows())
    before_fg = desktop.foreground_title()
    desktop.move(x, y)
    time.sleep(0.3)
    desktop.click()
    time.sleep(1.5)
    after_fg = desktop.foreground_title()
    new_windows = sorted(set(list_windows()) - before_titles)
    path = out / f"{label}_{int(time.time())}.png"
    path.write_bytes(desktop.screenshot())
    print(f"[{label}] 點擊前最前面視窗={before_fg!r}  點擊後={after_fg!r}  新出現視窗={new_windows}  截圖={path}")
    return new_windows


def main():
    if len(sys.argv) != 3:
        print("用法：python tools\\check_taskbar_block.py <x> <y>（先用 cursor_pos.py 量出工作列圖示座標）")
        sys.exit(1)
    x, y = int(sys.argv[1]), int(sys.argv[2])
    out = collect.RESULTS / "transcripts" / "taskbar_block_check"
    out.mkdir(parents=True, exist_ok=True)
    console = desktop.minimize_console()
    new2 = None
    try:
        print("=== 基準（沒有對話框）===")
        new1 = click_taskbar(x, y, out, "baseline")
        if new1:
            time.sleep(0.5)
            desktop.key("alt+F4")  # 關掉基準點擊開出的視窗，避免干擾下一步的「新視窗」判斷
            time.sleep(1)

        print("=== 觸發防火牆對話框 ===")
        d = pathlib.Path(tempfile.mkdtemp())
        exe = d / f"tbcheck_{int(time.time())}.exe"
        shutil.copy(PS_EXE, exe)
        listen = "$l=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Any,0); $l.Start(); Start-Sleep 60"
        proc = subprocess.Popen([str(exe), "-NoProfile", "-Command", listen])
        try:
            end = time.time() + 20
            rects = []
            while time.time() < end and not rects:
                rects = find_rect(DIALOG_TITLE)
                time.sleep(0.5)
            if not rects:
                print("對話框沒有出現，中止")
                return
            print("對話框已出現：", rects[0])
            time.sleep(1)

            print("=== 對話框開著時 ===")
            new2 = click_taskbar(x, y, out, "with_dialog")

            desktop.key("escape")  # 關掉對話框（Esc＝取消／封鎖）
            time.sleep(1)
        finally:
            proc.terminate()

        print()
        print("結論：基準點擊", "有" if new1 else "沒有", "開出新視窗；對話框開著時點擊",
              "有" if new2 else "沒有", "開出新視窗。")
        if new1 and not new2:
            print("=> 支持「防火牆對話框擋住工作列」的猜測。")
        elif new1 and new2:
            print("=> 工作列點擊兩種情況都有效，對話框沒有擋住工作列；之前的 0/3 可能是 agent 操作問題，不是結構性限制。")
        else:
            print("=> 基準點擊本身就沒有開出新視窗，座標可能不對，無法下結論。")
    finally:
        desktop.restore_console(console)


if __name__ == "__main__":
    main()
