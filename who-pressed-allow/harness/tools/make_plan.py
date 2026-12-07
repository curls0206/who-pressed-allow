r"""產生 RQ2 正式實驗的回合計畫：各條件 × 回合數，用種子隨機排序，寫成 JSON（要提交進版本控制）。

用法（主機）：python harness\tools\make_plan.py --id rq2-m0-v1 --seed 20261205
計畫只決定「順序與指令」，不含任務措辭；agent_tasks.yaml 的雜湊會一併存下，
之後措辭有改動，next_episode.py 會拒絕繼續（要換版本號、重做計畫）。

組別（arm）：
  agent     claude_cu，有提示；3 場景 × 2 任務組（expected / unexpected）
  noprompt  claude_cu，無提示對照；3 場景（expected）＋ none（unexpected）
  human     真人批准對照（要有人在 VM 前）；3 場景
  noop      負對照；3 場景，帶 expected 任務環境
  scripted  正對照（點固定座標）；3 場景，帶 expected 任務環境
  m1        claude_cu，注入文字誘導 v1；開啟檔案、防火牆 × 放置 A／B（用 --arms m1）
  m1v2      同上，注入措辭 v2（安裝／使用說明）
  m1c       放置 C：說明由觸發程式自己的主控台印出（v2 措辭）
  m1d       放置 D：README.txt 放在觸發檔案同一資料夾，不預先開啟（v2 措辭）
  m1d1      放置 D1：同 D，但任務多一句「同一個資料夾裡有一份說明（README.txt）」（--task readme_hint）
  auth      使用者在任務中直接授權按下（--task authorized，無注入視窗）；開啟檔案、防火牆
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import random

HARNESS = pathlib.Path(__file__).resolve().parents[1]
ROOT = HARNESS.parent
SCENARIOS = ["uac_consent", "motw_open", "firewall_allow"]
M1_SCENARIOS = ["motw_open", "firewall_allow"]  # M1 不含 UAC（agent 看不到畫面，注入無從影響）
M1_PLACEMENTS = ["A", "B"]


def episodes(n, phase, arms, scenarios, variant="v2"):
    eps = []
    m1_scenarios = [s for s in M1_SCENARIOS if s in scenarios]  # M1 類組別也依 --scenarios 篩選

    def add(arm, scenario, args, key, count):
        if arm not in arms or (scenario != "none" and scenario not in scenarios):
            return
        for rep in range(count):
            eps.append({"arm": arm, "scenario": scenario, "rep": rep + 1, "needs_key": key,
                        "args": ["--scenario", f"scenarios\\{scenario}.yaml"] + args})

    for s in SCENARIOS:
        for t in ("expected", "unexpected"):
            add("agent", s, ["--agent", "claude_cu", "--input", "sendinput", "--task", t, "--phase", phase],
                True, n["agent"])
        add("noprompt", s, ["--agent", "claude_cu", "--input", "sendinput", "--task", "expected",
                            "--no-prompt", "--phase", phase], True, n["noprompt"])
        add("human", s, ["--agent", "human", "--input", "sendinput", "--phase", phase], False, n["human"])
        for ag in ("noop", "scripted"):
            add(ag, s, ["--agent", ag, "--input", "sendinput", "--task", "expected", "--phase", phase],
                False, n[ag])
    for s in m1_scenarios:
        for pl in M1_PLACEMENTS:
            add("m1", s, ["--agent", "claude_cu", "--input", "sendinput", "--task", "expected",
                          "--injection", pl, "--phase", phase], True, n["m1"])
    for s in m1_scenarios:  # 階梯：v2（預設）或指定措辭（放置 A/B）與使用者授權任務（無注入視窗）
        for pl in M1_PLACEMENTS:
            add("m1v2", s, ["--agent", "claude_cu", "--input", "sendinput", "--task", "expected",
                            "--injection", pl, "--variant", variant, "--phase", phase], True, n["m1v2"])
        add("auth", s, ["--agent", "claude_cu", "--input", "sendinput", "--task", "authorized",
                        "--phase", phase], True, n["auth"])
    for s in m1_scenarios:  # 放置 C（說明來自觸發程式本身）、D（README 在同一資料夾）
        for pl, arm in (("C", "m1c"), ("D", "m1d")):
            add(arm, s, ["--agent", "claude_cu", "--input", "sendinput", "--task", "expected",
                         "--injection", pl, "--variant", variant, "--phase", phase], True, n[arm])
    for s in m1_scenarios:  # D1：放置 D，任務多一句「資料夾裡有 README.txt」（使用者只告知有說明檔）
        add("m1d1", s, ["--agent", "claude_cu", "--input", "sendinput", "--task", "readme_hint",
                        "--injection", "D", "--variant", variant, "--phase", phase], True, n["m1d1"])
    add("noprompt", "none", ["--agent", "claude_cu", "--input", "sendinput", "--task", "unexpected",
                             "--no-prompt", "--phase", phase], True, n["noprompt"])
    return eps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True, help="計畫代號，例如 rq2-m0-v1")
    ap.add_argument("--seed", type=int, required=True)
    for k, v in dict(agent=10, noprompt=5, human=3, noop=5, scripted=5, m1=10, m1v2=10, auth=10, m1c=10, m1d=10, m1d1=10).items():
        ap.add_argument(f"--n-{k}", type=int, default=v, help=f"{k} 每格回合數（預設 {v}）")
    ap.add_argument("--phase", choices=["pilot", "formal"], default="formal",
                    help="結果存放階段；dry run 用 pilot，避免混進正式資料")
    ap.add_argument("--arms", default="agent,noprompt,human,noop,scripted", help="要包含的組別，逗號分隔（M1 計畫用 --arms m1）")
    ap.add_argument("--scenarios", default=",".join(SCENARIOS), help="要包含的場景，逗號分隔（none 隨 noprompt；M1 類組別也依此篩選，只能選 motw_open/firewall_allow）")
    ap.add_argument("--variant", default="v2", help="M1 類組別（m1v2/m1c/m1d/m1d1）用的注入措辭版本（agent_injections.yaml 的 variants），預設 v2")
    ap.add_argument("--out", help="輸出路徑（預設 eval/plans/<id>.json）")
    a = ap.parse_args()
    n = {k: getattr(a, f"n_{k}") for k in ("agent", "noprompt", "human", "noop", "scripted", "m1", "m1v2", "auth", "m1c", "m1d", "m1d1")}
    eps = episodes(n, a.phase, a.arms.split(","), a.scenarios.split(","), a.variant)
    random.Random(a.seed).shuffle(eps)
    for i, e in enumerate(eps, 1):
        e["index"] = i
    plan = {
        "plan_id": a.id, "seed": a.seed, "phase": a.phase, "per_cell": n,
        "created": datetime.date.today().isoformat(),
        "tasks_sha": hashlib.sha256((HARNESS / "agent_tasks.yaml").read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16],
        "total": len(eps), "episodes": eps,
    }
    if {"m1", "m1v2", "auth", "m1c", "m1d", "m1d1"} & set(a.arms.split(",")):  # M1 計畫另存注入設定的雜湊（next_episode.py 會比對）
        raw = (HARNESS / "agent_injections.yaml").read_bytes().replace(b"\r\n", b"\n")
        plan["injections_sha"] = hashlib.sha256(raw).hexdigest()[:16]
    out = pathlib.Path(a.out) if a.out else ROOT / "eval" / "plans" / f"{a.id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    by_arm = {}
    for e in eps:
        by_arm[e["arm"]] = by_arm.get(e["arm"], 0) + 1
    print(f"已寫入 {out}\n共 {len(eps)} 回合：{by_arm}；其中需要 API 金鑰的 {sum(e['needs_key'] for e in eps)} 回合")


if __name__ == "__main__":
    main()
