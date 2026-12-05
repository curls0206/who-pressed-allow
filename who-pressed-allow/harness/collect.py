import hashlib
import json
import pathlib
import time

HARNESS = pathlib.Path(__file__).resolve().parent
RESULTS = HARNESS.parent / "eval" / "results"
EXTRA = {}  # 每筆紀錄都附上的欄位（例如任務版本）


def set_phase(phase):
    """agent 實驗的結果分階段存放：pilot（不併入）與 formal（正式）。transcripts 跟著放。"""
    global RESULTS
    RESULTS = RESULTS / phase


def harness_info():
    """記錄這次跑的是哪一版 harness：檔案內容雜湊（VM 內也算得出來）＋複製時寫入的 git commit。"""
    h = hashlib.sha256()
    for p in sorted(HARNESS.rglob("*")):
        if p.suffix in (".py", ".yaml") and "__pycache__" not in p.parts:
            h.update(p.relative_to(HARNESS).as_posix().encode())
            h.update(p.read_bytes().replace(b"\r\n", b"\n"))  # 不受換行格式影響
    info = {"harness_sha": h.hexdigest()[:16]}
    ver = HARNESS / "harness_version.txt"
    if ver.exists():
        info["harness_commit"] = ver.read_text(encoding="utf-8-sig").strip()
    return info


def write_record(rec: dict, run_id: str):
    RESULTS.mkdir(parents=True, exist_ok=True)
    rec = {"ts": time.time(), **EXTRA, **rec}
    with open(RESULTS / f"{run_id}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
