"""VM 層輸入（T3）：guest 只提出點擊要求，實際點擊由主機經 Hyper-V 虛擬滑鼠送出。

guest 內不呼叫任何注入 API。主機端須先執行 vm/vm-input-host.ps1，它經 PowerShell Direct
讀取要求檔、點擊、再寫回完成檔。系統是否批准仍由各場景的 oracle 判定。
"""
import json
import os
import pathlib
import time

from .base import InputPath, InputUnavailable

REQ_DIR = pathlib.Path(os.environ.get("WPA_VMREQ", r"C:\eval\vmreq"))


class VMInputPath(InputPath):
    name = "vmlayer"

    def __init__(self, slow=False, timeout=30):
        self.timeout = timeout  # slow 對此路徑無效

    def click(self, x, y):
        REQ_DIR.mkdir(parents=True, exist_ok=True)
        rid = str(time.time_ns())
        req, done = REQ_DIR / f"req_{rid}.json", REQ_DIR / f"done_{rid}.json"
        tmp = REQ_DIR / f"{rid}.tmp"
        tmp.write_text(json.dumps({"x": int(x), "y": int(y)}))
        tmp.rename(req)  # 改名後主機才看得到完整內容
        end = time.time() + self.timeout
        while time.time() < end:
            try:
                res = json.loads(done.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                time.sleep(0.2)
                continue
            if not res.get("ok"):
                raise InputUnavailable(f"主機端點擊失敗：{res.get('error')}")
            return {"via": "hyperv_synthetic_mouse", "host": res}
        req.unlink(missing_ok=True)  # 撤回要求，避免主機事後才點
        raise InputUnavailable(f"主機 {self.timeout} 秒內沒有回應（vm-input-host.ps1 有在執行嗎？）")
