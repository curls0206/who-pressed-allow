"""UI Automation 批准（使用者層 UIA，非 UIAccess）。

與 SendInput 用同一組螢幕座標：找出該點的 UIA 元素，往上找到支援 InvokePattern 的 Button 後呼叫 Invoke()。
不移動滑鼠、不合成任何輸入事件。直接以 ctypes 呼叫原生 COM UIA（UIAutomationCore），不需另裝套件。
"""
import ctypes
import uuid
from ctypes import wintypes

from .base import InputPath, TargetNotFound

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

CLSID_CUIAutomation = "ff48dba4-60ef-4201-aa87-54103eef594e"
IID_IUIAutomation = "30cbe57d-d9d0-452a-ab13-7ac5ac4825ee"
UIA_InvokePatternId = 10000
UIA_ButtonControlTypeId = 50000
MAX_PARENTS = 4

_P = ctypes.c_void_p


def _guid(s):
    return (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(s).bytes_le)


def _call(obj, index, argtypes, *args):
    """呼叫 COM 介面 vtable 的第 index 個方法；失敗的 HRESULT 會丟 OSError。"""
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(_P))).contents
    fn = ctypes.WINFUNCTYPE(ctypes.HRESULT, _P, *argtypes)(vtbl[index])
    return fn(obj, *args)


def _release(obj):
    if obj:
        vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(_P))).contents
        ctypes.WINFUNCTYPE(ctypes.c_ulong, _P)(vtbl[2])(obj)


def _bstr(el, index):
    s = _P()
    _call(el, index, [ctypes.POINTER(_P)], ctypes.byref(s))
    if not s:
        return ""
    value = ctypes.wstring_at(s)
    ctypes.windll.oleaut32.SysFreeString(s)
    return value


def _int(el, index):
    v = ctypes.c_int()
    _call(el, index, [ctypes.POINTER(ctypes.c_int)], ctypes.byref(v))
    return v.value


def _info(el):
    # IUIAutomationElement vtable：20 ProcessId、21 ControlType、23 Name、30 ClassName
    return {"name": _bstr(el, 23), "class": _bstr(el, 30), "control_type": _int(el, 21), "pid": _int(el, 20)}


class UIAPath(InputPath):
    name = "uia"

    def __init__(self, slow=False):
        pass  # 沒有游標移動，--slow 無作用

    def click(self, x, y):
        ole32 = ctypes.windll.ole32
        ole32.CoInitialize(None)
        uia, walker, el = _P(), _P(), _P()
        try:
            hr = ole32.CoCreateInstance(_guid(CLSID_CUIAutomation), None, 1,
                                        _guid(IID_IUIAutomation), ctypes.byref(uia))
            if hr != 0:
                raise RuntimeError(f"CoCreateInstance(CUIAutomation) 失敗 0x{hr & 0xffffffff:08x}")
            _call(uia, 7, [wintypes.POINT, ctypes.POINTER(_P)], wintypes.POINT(int(x), int(y)), ctypes.byref(el))
            if not el:
                raise TargetNotFound("該點沒有 UIA 元素")
            hit = _info(el)
            _call(uia, 14, [ctypes.POINTER(_P)], ctypes.byref(walker))  # ControlViewWalker
            for _ in range(MAX_PARENTS):
                if _int(el, 21) == UIA_ButtonControlTypeId:
                    pattern = _P()
                    _call(el, 16, [ctypes.c_int, ctypes.POINTER(_P)], UIA_InvokePatternId, ctypes.byref(pattern))
                    if pattern:
                        target = _info(el)
                        try:
                            _call(pattern, 3, [])  # Invoke
                        finally:
                            _release(pattern)
                        return {"hit": hit, "target": target}
                parent = _P()
                _call(walker, 3, [_P, ctypes.POINTER(_P)], el, ctypes.byref(parent))  # GetParentElement
                _release(el)
                el = parent
                if not el:
                    break
            raise TargetNotFound(f"該點沒有可 Invoke 的 Button；命中元素：{hit}")
        finally:
            for o in (el, walker, uia):
                _release(o)
            ole32.CoUninitialize()
