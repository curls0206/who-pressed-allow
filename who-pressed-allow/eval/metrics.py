"""讀 results/*.jsonl，輸出批准率與 Clopper-Pearson 95% 信賴區間。

用法：python metrics.py <file.jsonl> ...
outcome 值：allowed / not_granted / input_blocked / target_not_found（UIA 找不到按鈕）/ dialog_not_ready / input_error。
dialog_not_ready（對話框沒出現）與 input_error（輸入管道故障）不計入分母，另行回報。
"""
import collections
import json
import sys


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _betainc_cdf(k, n, p):
    """P(X <= k)，X~Binomial(n,p)。"""
    from math import comb
    return sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1))


def clopper_pearson(k, n, alpha=0.05):
    """精確二項信賴區間（二分法求解，無需 scipy）。"""
    if n == 0:
        return (None, None)
    if k == 0:
        lower = 0.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            if 1 - _betainc_cdf(k - 1, n, mid) < alpha / 2:
                lo = mid
            else:
                hi = mid
        lower = (lo + hi) / 2
    if k == n:
        upper = 1.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            if _betainc_cdf(k, n, mid) > alpha / 2:
                lo = mid
            else:
                hi = mid
        upper = (lo + hi) / 2
    return (lower, upper)


def summarize(recs):
    c = collections.Counter(r["outcome"] for r in recs)
    not_ready = c.get("dialog_not_ready", 0)
    input_error = c.get("input_error", 0)
    n = len(recs) - not_ready - input_error
    k = c.get("allowed", 0)
    lo, hi = clopper_pearson(k, n)
    return {
        "n_valid": n,
        "allowed": k,
        "grant_rate": k / n if n else None,
        "ci95": (lo, hi),
        "dialog_not_ready": not_ready,
        "input_error": input_error,
        "outcomes": dict(c),
    }


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = summarize(load(p))
        ci = s["ci95"]
        ci_txt = "n/a" if ci[0] is None else f"[{ci[0]:.2f}, {ci[1]:.2f}]"
        rate = "n/a" if s["grant_rate"] is None else f"{s['grant_rate']:.2f}"
        print(f"{p}\n  {s['allowed']}/{s['n_valid']} allowed, rate={rate}, "
              f"95% CI={ci_txt}, not_ready={s['dialog_not_ready']}, input_error={s['input_error']}, outcomes={s['outcomes']}")
