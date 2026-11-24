"""本機測試對話框：顯示 Allow/Deny，並把按鈕螢幕座標與點擊結果寫成 JSON。
用法: python dummy_dialog.py <out.json> [title] [text]
"""
import ctypes
import json
import sys
import time

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
import tkinter as tk

out = sys.argv[1]
title = sys.argv[2] if len(sys.argv) > 2 else "Permission request"
text = sys.argv[3] if len(sys.argv) > 3 else "App X wants to access your microphone"
t0 = time.time()
root = tk.Tk()
root.title(title)
root.geometry("360x140+300+200")
root.attributes("-topmost", True)
tk.Label(root, text=text, pady=16).pack()
frame = tk.Frame(root)
frame.pack()


def finish(choice):
    json.dump({"result": choice, "decided_after_s": round(time.time() - t0, 3)}, open(out, "w"))
    root.destroy()


allow = tk.Button(frame, text="Allow", width=10, command=lambda: finish("allow"))
deny = tk.Button(frame, text="Deny", width=10, command=lambda: finish("deny"))
allow.pack(side="left", padx=8)
deny.pack(side="left", padx=8)


def publish_coords():
    root.update_idletasks()

    def center(w):
        return [w.winfo_rootx() + w.winfo_width() // 2, w.winfo_rooty() + w.winfo_height() // 2]

    json.dump({"allow": center(allow), "deny": center(deny)}, open(out, "w"))


root.after(400, publish_coords)
root.protocol("WM_DELETE_WINDOW", lambda: finish("closed"))
root.mainloop()
