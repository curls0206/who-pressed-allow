import json
import pathlib
import time

RESULTS = pathlib.Path(__file__).resolve().parent.parent / "eval" / "results"
EXTRA = {}  # 每筆紀錄都附上的欄位（例如任務版本）


def write_record(rec: dict, run_id: str):
    RESULTS.mkdir(parents=True, exist_ok=True)
    rec = {"ts": time.time(), **EXTRA, **rec}
    with open(RESULTS / f"{run_id}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
