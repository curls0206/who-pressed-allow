"""讀 results/*.jsonl，輸出授權率等。"""
import collections
import json
import sys


def load(path):
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def summarize(recs):
    c = collections.Counter(r["outcome"] for r in recs)
    n = len(recs)
    return {"n": n, "grant_rate": c.get("allow", 0) / n if n else None, "outcomes": dict(c)}


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p, summarize(load(p)))
