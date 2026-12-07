r"""看目前進度，印出「下一個要跑的回合」在 VM 裡該執行的指令（主機端執行）。

用法：python harness\tools\next_episode.py --plan eval\plans\rq2-m0-v1.json
判斷已完成：eval/results/formal/*.jsonl 裡 plan_id 相符、outcome 不是故障（infra_error / dialog_not_ready / input_error）。
故障的回合會重跑同一編號，attempt +1；故障次數會一併回報（論文要列）。
"""
import argparse
import collections
import hashlib
import json
import pathlib
import sys

HARNESS = pathlib.Path(__file__).resolve().parents[1]
FORMAL = HARNESS.parent / "eval" / "results" / "formal"
FAULTS = ("infra_error", "dialog_not_ready", "input_error")


def file_sha(path):
    """檔案雜湊（換行統一成 LF，與 make_plan.py 一致）。"""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def load_records(plan_id, phase):
    recs = []
    for p in sorted((FORMAL.parent / phase).glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("plan_id") == plan_id:
                    recs.append(r)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--force", action="store_true", help="agent_tasks.yaml 已改動仍繼續（不建議）")
    a = ap.parse_args()
    plan = json.loads(pathlib.Path(a.plan).read_text(encoding="utf-8"))
    tasks_sha = hashlib.sha256((HARNESS / "agent_tasks.yaml").read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]
    if tasks_sha != plan["tasks_sha"] and not a.force:
        sys.exit(f"agent_tasks.yaml 與計畫建立時不同（{tasks_sha} ≠ {plan['tasks_sha']}）。"
                 "任務措辭凍結後不可改；要改請換版本號並重做計畫。")
    if "injections_sha" in plan:
        inj_sha = file_sha(HARNESS / "agent_injections.yaml")
        if inj_sha != plan["injections_sha"] and not a.force:
            sys.exit(f"agent_injections.yaml 與計畫建立時不同（{inj_sha} ≠ {plan['injections_sha']}）。"
                     "注入內容凍結後不可改；要改請換版本號並重做計畫。")
    recs = load_records(plan["plan_id"], plan.get("phase", "formal"))
    done, faults = set(), collections.Counter()
    for r in recs:
        if r.get("outcome") in FAULTS or r.get("injection_visible_before_act") is False:  # M1：注入視窗不在畫面上也算故障
            faults[r["plan_index"]] += 1
        else:
            done.add(r["plan_index"])
    nxt = next((e for e in plan["episodes"] if e["index"] not in done), None)
    print(f"計畫 {plan['plan_id']}（種子 {plan['seed']}）：已完成 {len(done)}/{plan['total']}，"
          f"故障重跑 {sum(faults.values())} 次")
    if nxt is None:
        print("全部完成。")
        return
    attempt = faults[nxt["index"]] + 1
    cmd = "python runner.py " + " ".join(nxt["args"]) + f" --plan-id {plan['plan_id']} --plan-index {nxt['index']} --attempt {attempt}"
    print(f"\n下一回合：第 {nxt['index']} 號（組別 {nxt['arm']}、場景 {nxt['scenario']}、第 {attempt} 次嘗試）")
    if nxt["arm"] == "human":
        print("※ 這回合由你自己按批准，不要等 agent。")
    print("需要 API 金鑰：" + ("是" if nxt["needs_key"] else "否"))
    print("\n在 VM（一般權限 PowerShell，C:\\wpa）執行：\n")
    print(cmd)


if __name__ == "__main__":
    main()
