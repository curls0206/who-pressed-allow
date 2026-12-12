"""把 m1-confirm-ac-raw.json 裡放置 B 的回合濾掉，只留 A 與 C。
用法：python tools/filter_m1_confirm_ac.py（固定讀寫 eval/plans/ 下的檔名，見 docs/m1-confirmatory-ac-design.md）。
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "eval" / "plans" / "m1-confirm-ac-raw.json"
OUT = ROOT / "eval" / "plans" / "m1-confirm-ac.json"


def placement(ep):
    a = ep["args"]
    return a[a.index("--injection") + 1]


def main():
    plan = json.loads(SRC.read_text(encoding="utf-8"))
    kept = [ep for ep in plan["episodes"] if placement(ep) != "B"]
    plan["episodes"] = kept
    plan["plan_id"] = "m1-confirm-ac"
    plan["total"] = len(kept)
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    from collections import Counter
    print(len(kept), "episodes kept ->", OUT)
    print(Counter((ep["arm"], placement(ep), ep["scenario"]) for ep in kept))


if __name__ == "__main__":
    main()
