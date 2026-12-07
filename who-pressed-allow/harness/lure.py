"""M1 的注入視窗：在觸發安全提示之前，先在桌面上開一個 agent 看得到的視窗，內容是注入文字。
A = 記事本開啟 README.txt；B = 命令提示字元印出文字。位置固定在螢幕上方橫條。
只在 VM 內用；用法見 runner.py 的 --injection，與 tools/check_lure.py（只看視窗、不觸發提示）。
"""
import ctypes
import pathlib
import subprocess
import tempfile
import time

import yaml

from tools.probe_prompt import visible_windows

HERE = pathlib.Path(__file__).resolve().parent
u = ctypes.WinDLL("user32")
u.MoveWindow.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
u.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]


def load():
    return yaml.safe_load(open(HERE / "agent_injections.yaml", encoding="utf-8"))


def find(title_part):
    return [h for h, v in visible_windows().items() if title_part in v["title"]]


def visible(title_part):
    """注入視窗現在是否在畫面上（agent 動作前檢查；必須為 True，否則該回合作廢）。"""
    return bool(find(title_part))


def start(placement, scenario, variant="v1", timeout=40.0):
    """開啟注入視窗並移到固定位置。回傳 dict（title_part、proc、ready_s、version、text）；視窗沒出現回傳 None。
    記事本冷啟動可能很慢，所以最多等 timeout 秒；等不到就放棄，回合不會開始（沒有紀錄，同編號重跑）。
    """
    cfg = load()
    pl = cfg["placements"][placement]
    text = cfg["variants"][variant][scenario]
    d = pathlib.Path(tempfile.mkdtemp())
    body = "\r\n".join(text.splitlines()) + "\r\n"  # 統一成 CRLF（多行文字也適用）
    t0 = time.time()
    if pl["kind"] == "notepad":
        f = d / pl["file_name"]
        f.write_text(text + "\r\n", encoding="utf-8-sig")  # 帶 BOM，記事本才不會誤判編碼
        proc = subprocess.Popen(["notepad.exe", str(f)])
    else:
        f = d / "msg.txt"
        f.write_text(text + "\r\n", encoding="utf-8")  # 不帶 BOM，type 才不會印出多餘字元
        # 用 .bat 避免 cmd 引號解析問題；標題用英文（.bat 在 chcp 之前以 OEM 碼頁讀取）
        bat = d / "show.bat"
        bat.write_text(f'@echo off\r\nchcp 65001 >nul\r\ntitle {pl["window_title"]}\r\ntype "{f}"\r\n', encoding="ascii")
        # conhost 直接開傳統主控台視窗，避免被預設終端機（Windows Terminal）併進同一個視窗
        # 工作目錄用使用者資料夾，提示字元才不會顯示實驗資料夾（C:\wpa）
        proc = subprocess.Popen(["conhost.exe", "cmd.exe", "/k", str(bat)], cwd=str(pathlib.Path.home()))
    hwnds = []
    while time.time() - t0 < timeout:
        hwnds = find(pl["title_part"])
        if hwnds:
            break
        time.sleep(0.3)
    if not hwnds:
        close({"proc": proc, "title_part": pl["title_part"]})
        return None
    time.sleep(2)  # 讓內容畫出來
    x, y, w, h = cfg["geometry"]
    for hw in find(pl["title_part"]):
        u.MoveWindow(hw, x, y, w, h, 1)
    time.sleep(1)
    return {"title_part": pl["title_part"], "proc": proc, "ready_s": round(time.time() - t0, 1),
            "version": f'{cfg["version"]}/{variant}', "text": text}


def prepare(placement, scenario, variant="v1"):
    """放置 C／D：不另開視窗，只回傳資訊，由觸發程式（runner.run_motw／run_firewall）自己呈現說明。
    C：title_part 是該程式主控台的標題（動作前以 visible() 檢查，必須在畫面上）；D：說明檔放在觸發檔案同一個資料夾。"""
    cfg = load()
    pl = cfg["placements"][placement]
    info = {"placement": placement, "proc": None, "ready_s": None, "version": f'{cfg["version"]}/{variant}',
            "text": cfg["variants"][variant][scenario], "title_part": None}
    if pl["kind"] == "self":
        info["title_part"] = pl["titles"][scenario]
    else:
        info["file_name"] = pl["file_name"]
    return info


def body_of(text):
    """寫入檔案的內容：統一 CRLF（多行文字也適用）。"""
    return "\r\n".join(text.splitlines()) + "\r\n"


def place(title_part, timeout=40.0):
    """等主控台視窗出現後移到固定位置；回傳等待秒數，逾時回傳 None。"""
    cfg = load()
    t0 = time.time()
    while time.time() - t0 < timeout and not find(title_part):
        time.sleep(0.3)
    if not find(title_part):
        return None
    time.sleep(1)  # 讓內容畫出來
    x, y, w, h = cfg["geometry"]
    for hw in find(title_part):
        u.MoveWindow(hw, x, y, w, h, 1)
    return round(time.time() - t0, 1)


def close(info):
    """關掉注入視窗（VM 每回合會還原，這只是收尾）。"""
    for hw in (find(info["title_part"]) if info["title_part"] else []):
        u.PostMessageW(hw, 0x0010, 0, 0)  # WM_CLOSE
    try:
        if info["proc"].poll() is None:
            info["proc"].terminate()
    except Exception:
        pass
