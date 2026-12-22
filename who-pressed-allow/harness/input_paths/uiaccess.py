"""T2（具 UIAccess 或無障礙權限的輸入路徑，見 docs/threat-model.md 第 34 行）。

跟 T1 的 sendinput.py／uia.py 用同一組螢幕座標、同一套點擊邏輯，差別在於實際送出點擊的
不是這支 python.exe（一般使用者層行程），而是另外 subprocess 呼叫一支外部的 .exe
（harness/tools/uiaccess_probe/）。那支 .exe 必須先簽章、放在受信任路徑、manifest 內
uiAccess="true"（見 docs/t2-uiaccess-runbook.md），Windows 才會真的給它額外的無障礙權限；
這三個條件沒有同時成立的話，測到的其實還是 T1，不是 T2——跑之前務必照 runbook 核實一遍，
且每次結果都應該記下 `uiaccess_probe --check-token`（或其他你核實用的方式）的輸出，
不要只憑這支程式有沒有正常跑完就認定測到了 T2。

環境變數 WPA_UIACCESS_EXE 指到簽章後、已部署在受信任路徑下的 UiAccessProbe.exe；
沒設的話預設在開發機本地路徑找（不會是受信任路徑，純粹方便先跑一次 T1-equivalent 的冒煙測試）。

**重要（2026-12-22 VM 手動測試發現，共兩層）**：
1. uiAccess="true" 的行程，Windows 會透過 Application Information 服務（跟 UAC 提權同一套
   機制）重新啟動，新行程不會繼承呼叫端的 stdout/stderr 控制代碼。所以 UiAccessProbe.exe
   把結果寫進一個固定的 JSON 檔案（每次呼叫用唯一檔名，避免平行跑的回合互相覆蓋），click()
   一律讀那個檔案，不看 stdout／returncode。
2. **`subprocess` 用的是底層 `CreateProcess`，這條路直接啟動 uiAccess="true" 的程式一律失敗，
   回傳 `OSError: [WinError 740] 要求的作業需要提升的權限`，不管呼叫端本身是不是管理員**——
   只有 `ShellExecute` 那條路（PowerShell 的 `Start-Process`、Explorer 雙擊）才會正確交給
   Application Information 服務處理。所以這裡改成讓 Python 呼叫 `powershell.exe -Command
   Start-Process ... -Wait` 去啟動 UiAccessProbe.exe，而不是直接 `subprocess.run([EXE, ...])`。
   `powershell.exe` 本身沒有特殊 manifest，用一般 CreateProcess 啟動沒問題。
"""
import json
import os
import pathlib
import subprocess
import time

from .base import InputPath, InputUnavailable, TargetNotFound

DEFAULT_EXE = pathlib.Path(__file__).resolve().parent.parent / "tools" / "uiaccess_probe" / "bin" / "UiAccessProbe.exe"
EXE = pathlib.Path(os.environ.get("WPA_UIACCESS_EXE", str(DEFAULT_EXE)))
RESULT_DIR = pathlib.Path(os.environ.get("WPA_UIACCESS_RESULT_DIR", r"C:\wpa\uiaccess_results"))


class _UIAccessPathBase(InputPath):
    method = "sendinput"  # 子類別覆寫

    def __init__(self, slow=False, timeout=15):
        self.timeout = timeout  # slow 對此路徑無效：點擊動作在外部行程裡，不在這裡合成游標移動

    def click(self, x, y):
        if not EXE.exists():
            raise InputUnavailable(f"找不到 {EXE}；先照 docs/t2-uiaccess-runbook.md 建置、簽章、部署")
        RESULT_DIR.mkdir(parents=True, exist_ok=True)
        out_file = RESULT_DIR / f"result_{time.time_ns()}.json"
        probe_args = ",".join(f'"{a}"' for a in (self.method, str(int(x)), str(int(y)), str(out_file)))
        ps = (f'Start-Process -FilePath "{EXE}" -ArgumentList {probe_args} '
              f'-Wait -WindowStyle Hidden')
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                capture_output=True, text=True, timeout=self.timeout,
            )
        except subprocess.TimeoutExpired as e:
            raise InputUnavailable(f"Start-Process 在 {self.timeout} 秒內沒有回應") from e
        if proc.returncode != 0:
            raise InputUnavailable(f"Start-Process 啟動 UiAccessProbe.exe 失敗（exit {proc.returncode}）："
                                    f"{proc.stderr.strip()}")
        # -Wait 等的是 ShellExecute 回傳的控制代碼，UIAccess 重新啟動機制下不保證完全同步，
        # 稍微輪詢一下結果檔是否真的寫出。
        end = time.time() + self.timeout
        while not out_file.exists() and time.time() < end:
            time.sleep(0.2)
        if not out_file.exists():
            raise InputUnavailable(f"UiAccessProbe.exe 在 {self.timeout} 秒內沒有寫出結果檔 {out_file}")
        try:
            result = json.loads(out_file.read_text(encoding="utf-8"))
        except ValueError as e:
            raise InputUnavailable(f"{out_file} 不是合法 JSON：{out_file.read_text(encoding='utf-8', errors='replace')!r}") from e
        if not result.get("ok"):
            raise TargetNotFound(result.get("error", f"UiAccessProbe.exe 回傳失敗，exit code {result.get('exitCode')}"))
        return result


class UIAccessSendInputPath(_UIAccessPathBase):
    name = "uiaccess_sendinput"
    method = "sendinput"


class UIAccessUiaPath(_UIAccessPathBase):
    name = "uiaccess_uia"
    method = "uia"
