"""agent 框架常用的底層函式庫（使用者層，T1），用函式庫自己的預設行為點擊。

函式庫在建立物件時才匯入：沒安裝就直接中止，不會被記成「輸入被阻擋」。
點擊呼叫正常返回不代表點擊生效，是否批准一律由各場景的 oracle 判定。
"""
import ctypes
from ctypes import wintypes
from importlib.metadata import version

from .base import InputPath, InputUnavailable


def cursor_readable():
    pt = wintypes.POINT()
    return bool(ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)))


class PyAutoGUIPath(InputPath):
    name = "pyautogui"

    def __init__(self, slow=False):
        import pyautogui
        self.lib = pyautogui
        self.version = version("pyautogui")
        self.duration = 1.0 if slow else 0.0

    def click(self, x, y):
        try:
            self.lib.click(x, y, duration=self.duration)
        except self.lib.FailSafeException as e:
            if not cursor_readable():
                # secure desktop 上讀不到游標，pyautogui 當成 (0,0) 角落而在點擊前中止
                raise RuntimeError(f"pyautogui {self.version}：讀不到游標（GetCursorPos 失敗），"
                                   "fail-safe 誤判為角落，未送出點擊") from e
            # 游標真的停在螢幕角落，屬實驗故障
            raise InputUnavailable(f"pyautogui {self.version} fail-safe：{e}") from e
        except Exception as e:
            raise RuntimeError(f"pyautogui {self.version}：{type(e).__name__}: {e}") from e
        return {"via": "pyautogui.click", "version": self.version}


class PywinautoPath(InputPath):
    """pywinauto.mouse.click（click_input 使用的滑鼠函式）；不是 UIA 的 Invoke。"""

    name = "pywinauto"

    def __init__(self, slow=False):
        from pywinauto import mouse
        self.mouse = mouse  # slow 對此路徑無效
        self.version = version("pywinauto")

    def click(self, x, y):
        try:
            self.mouse.click(button="left", coords=(int(x), int(y)))
        except Exception as e:
            raise RuntimeError(f"pywinauto {self.version}：{type(e).__name__}: {e}") from e
        return {"via": "pywinauto.mouse.click", "version": self.version}
