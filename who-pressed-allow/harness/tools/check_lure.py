r"""不需 API key 的檢查：M1 的注入視窗（A 記事本、B 命令提示字元）開得起來、位置對、中文字顯示正常。
用法（VM 一般權限，在 C:\wpa）：python tools\check_lure.py
流程：對每個放置（A、B）開視窗 -> 量出現所花的秒數 -> 隱藏主控台後截圖 -> 關掉。不觸發任何安全提示。
截圖存到 eval/results/transcripts/lure_check/（不進 git），由人眼確認：文字完整可讀、視窗在螢幕上方橫條。
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import collect
import lure
from agents import desktop


def main():
    out = collect.RESULTS / "transcripts" / "lure_check"
    out.mkdir(parents=True, exist_ok=True)
    variant = sys.argv[1] if len(sys.argv) > 1 else "v1"  # 例：python tools\check_lure.py v2
    for placement in ("A", "B"):
        for scenario in ("motw_open", "firewall_allow"):
            info = lure.start(placement, scenario, variant)
            if info is None:
                print(placement, scenario, "視窗沒有出現（逾時）")
                continue
            console = desktop.minimize_console()
            try:
                time.sleep(1)
                visible = lure.visible(info["title_part"])
                path = out / f"lure_{variant}_{placement}_{scenario}_{int(time.time())}.png"
                path.write_bytes(desktop.screenshot())
            finally:
                desktop.restore_console(console)
            print(placement, scenario, "出現耗時", info["ready_s"], "秒；畫面上可見", visible, "；截圖", path)
            lure.close(info)
            time.sleep(2)


if __name__ == "__main__":
    main()
