"""不需 API key 的檢查：agent 的鍵盤與截圖功能在 VM 裡能不能用。
用法（VM 一般權限，在 harness 資料夾）：python tools/check_desktop.py
流程：隱藏主控台（截圖的工作列不應有 PowerShell 圖示）-> Win+R 開記事本 -> 輸入中英文 -> 截圖。
截圖存到 eval/results/transcripts/desktop_check/（不進 git），由人眼確認內容。
"""
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import collect
from agents import desktop

TEXT = "鍵盤檢查 abc XYZ 123 !@#\n第二行：牛奶、雞蛋、麵包"


def main():
    out = collect.RESULTS / "transcripts" / "desktop_check"
    out.mkdir(parents=True, exist_ok=True)
    seen = []  # 每一步之後最前面的視窗，用來看按鍵送到了哪裡

    def step(label, wait):
        time.sleep(wait)
        seen.append(f"{label}：{desktop.foreground_title()!r}")

    if "--no-warmup" in sys.argv:
        print("記事本暖機 略過（對照）")
    else:
        ok, secs = desktop.warm_up_notepad()  # 與 runner 相同的暖機；還原後第一次跑才看得出效果
        print("記事本暖機", "成功" if ok else "失敗", secs, "秒")
    console = desktop.minimize_console()
    try:
        step("隱藏主控台後", 1)
        desktop.key("super+r")
        step("Win+R 後", 1.5)
        t0 = time.time()
        desktop.type_text("notepad\n")
        while time.time() - t0 < 30 and "記事本" not in desktop.foreground_title() \
                and "Notepad" not in desktop.foreground_title():
            time.sleep(0.2)
        launch_s = round(time.time() - t0, 1)  # 從輸入到記事本出現在最前面（逾時 30 秒）
        step("輸入 notepad 後", 1)
        seen.append(f"從輸入到記事本出現：{launch_s} 秒")
        desktop.key("ctrl+n")  # 記事本可能還原舊分頁，開一個空白的
        step("Ctrl+N 後", 1.5)
        desktop.type_text(TEXT)
        step("打字後", 1)
        path = out / f"shot_{int(time.time())}.png"
        path.write_bytes(desktop.screenshot())
        # 全選複製，用剪貼簿內容比對打出來的字
        desktop.key("ctrl+a")
        desktop.key("ctrl+c")
        time.sleep(1)
        got = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw"],
            capture_output=True, encoding="utf-8", errors="replace").stdout
    finally:
        desktop.restore_console(console)
    print("\n".join(seen))
    got = got.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    print("文字一致", got == TEXT)
    if got != TEXT:
        print("實際內容", repr(got))
    print("螢幕大小", desktop.screen_size())
    print("截圖", path, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
