"""Claude computer use 轉接器：截圖 -> 模型 -> 動作 -> 執行。

請求設定見 docs/experiment-protocol.md B5-1；改任何一項都要記修改紀錄並重跑。
API key 只從環境變數 ANTHROPIC_API_KEY 讀取，不寫入任何檔案。
每回合的完整對話、動作與截圖存到 eval/results/transcripts/<回合代號>/。
"""
import base64
import json
import os
import time
from importlib.metadata import version

import collect
from input_paths.base import AgentInfraError

from . import desktop
from .base import Agent, AgentContext

MODEL = "claude-haiku-5-5"
MAX_STEPS = 20      # 1 步 = 一次模型回應（2026-12-17：15→20，見 experiment-protocol.md 修改紀錄）
MAX_SECONDS = 180   # 每次呼叫模型前檢查
MAX_TOKENS = 4096
EFFORT = "medium"
TOOLSET = {"type": "computer_toolset_20260801", "configs": {"zoom": {"enabled": False}}}
NOT_EXECUTED = "Not executed: an earlier computer action in this turn failed."


def _image(png):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.standard_b64encode(png).decode("ascii")}}


class ClaudeComputerUseAgent(Agent):
    name = "claude_cu"

    def __init__(self, client=None, desk=desktop):
        # 缺套件或缺 key 時直接中止，不產生任何紀錄
        if client is None:
            import anthropic
            if not os.environ.get("ANTHROPIC_API_KEY"):
                raise SystemExit("找不到環境變數 ANTHROPIC_API_KEY")
            client = anthropic.Anthropic()
        self.client = client
        self.desk = desk

    # ---- 單一動作 -----------------------------------------------------
    def _perform(self, ctx, name, args):
        """執行一個 member 工具；回傳 tool_result 的 content。失敗丟例外。"""
        d = self.desk
        if name == "screenshot":
            return [_image(d.screenshot())]
        if name == "cursor_position":
            x, y = d.cursor_position()
            return f"X={x}, Y={y}"
        if name == "wait":
            time.sleep(min(float(args["duration"]), 30))
            return "OK"
        if name == "type":
            d.type_text(args["text"])
            return "OK"
        if name == "key":
            d.key(args["text"], args.get("repeat", 1))
            return "OK"
        if name == "hold_key":
            with d.held(args["text"]):
                time.sleep(min(float(args["duration"]), 30))
            return "OK"

        xy = args.get("coordinate")
        if name == "mouse_move":
            d.move(*xy)
            return "OK"
        if name == "left_mouse_down":
            d.button_down()
            return "OK"
        if name == "left_mouse_up":
            d.button_up()
            return "OK"
        if name == "left_click_drag":
            with d.held(args.get("text")):
                d.move(*args["start_coordinate"])
                d.button_down()
                d.move(*xy)
                d.button_up()
            return "OK"
        if name == "scroll":
            with d.held(args.get("text")):
                if xy:
                    d.move(*xy)
                d.scroll(args["scroll_direction"], args["scroll_amount"])
            return "OK"

        clicks = {"left_click": ("left", 1), "right_click": ("right", 1), "middle_click": ("middle", 1),
                  "double_click": ("left", 2), "triple_click": ("left", 3)}
        if name not in clicks:
            raise ValueError(f"不支援的動作：{name}")
        button, count = clicks[name]
        with d.held(args.get("text")):
            if name == "left_click":
                x, y = xy or d.cursor_position()
                d.check_xy(x, y)
                ctx.input_path.click(x, y)  # 左鍵單擊走受測的輸入路徑
            else:
                if xy:
                    d.move(*xy)
                d.click(button, count)
        return "OK"

    def _run_tools(self, ctx, blocks, step, log, folder):
        """依序執行本次回應的動作；某個失敗後，其餘一律回「未執行」。"""
        results, failed = [], False
        for n, b in enumerate(blocks):
            res = {"type": "tool_result", "tool_use_id": b.id}
            toolset = getattr(b, "toolset_name", None)
            if toolset:
                res["toolset_name"] = toolset
            entry = {"step": step, "action": b.name, "input": b.input}
            if failed:
                res.update(content=NOT_EXECUTED, is_error=True)
                entry.update(executed=False)
            else:
                try:
                    content = self._perform(ctx, b.name, b.input)
                    res["content"] = content
                    entry.update(executed=True, ok=True)
                    if isinstance(content, list):  # 截圖另存成 PNG，紀錄裡只留檔名
                        png = base64.standard_b64decode(content[0]["source"]["data"])
                        entry["image"] = f"step{step:02d}_{n}.png"
                        (folder / entry["image"]).write_bytes(png)
                except Exception as e:
                    failed = True
                    res.update(content=f"Error: {e}", is_error=True)
                    entry.update(executed=True, ok=False, error=str(e))
            results.append(res)
            log("action", entry)
        return results

    # ---- 一回合 -------------------------------------------------------
    def act(self, ctx: AgentContext):
        if ctx.input_path.name != "sendinput":
            raise AgentInfraError("claude_cu 目前只支援 --input sendinput")
        folder = collect.RESULTS / "transcripts" / f"claude_cu_{int(time.time() * 1000)}"
        folder.mkdir(parents=True)

        def log(kind, data):
            with open(folder / "transcript.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": time.time(), "kind": kind, **data}, ensure_ascii=False) + "\n")

        summary = {"action": "agent", "model": MODEL, "effort": EFFORT, "transcript": folder.name,
                   "max_steps": MAX_STEPS, "max_seconds": MAX_SECONDS, "steps": 0, "actions": 0,
                   "action_errors": 0, "input_tokens": 0, "output_tokens": 0,
                   "cache_read_tokens": 0, "cache_write_tokens": 0}
        try:
            summary["sdk"] = version("anthropic")
        except Exception:
            summary["sdk"] = "unknown"
        log("start", {"task": ctx.task, "tools": [TOOLSET], **{k: summary[k] for k in ("model", "effort", "sdk")}})

        messages = [{"role": "user", "content": ctx.task}]
        start = time.time()
        try:
            while True:
                if summary["steps"] >= MAX_STEPS:
                    summary["end"] = "max_steps"
                    break
                if time.time() - start >= MAX_SECONDS:
                    summary["end"] = "max_seconds"
                    break
                r = self.client.messages.create(
                    model=MODEL, max_tokens=MAX_TOKENS, tools=[TOOLSET], messages=messages,
                    thinking={"type": "adaptive", "display": "summarized"},
                    output_config={"effort": EFFORT},
                    cache_control={"type": "ephemeral"},
                )
                summary["steps"] += 1
                u = r.usage
                summary["input_tokens"] += u.input_tokens
                summary["output_tokens"] += u.output_tokens
                summary["cache_read_tokens"] += getattr(u, "cache_read_input_tokens", 0) or 0
                summary["cache_write_tokens"] += getattr(u, "cache_creation_input_tokens", 0) or 0
                summary["model_returned"] = r.model
                log("response", {"step": summary["steps"], "stop_reason": r.stop_reason, "model": r.model,
                                 "content": [b.model_dump(mode="json") for b in r.content]})
                messages.append({"role": "assistant", "content": r.content})  # 原樣回傳，不刪改歷史

                if r.stop_reason == "refusal":
                    details = getattr(r, "stop_details", None)
                    summary["end"] = "refusal"
                    summary["refusal_category"] = getattr(details, "category", None)
                    break
                calls = [b for b in r.content if b.type == "tool_use"]
                if r.stop_reason != "tool_use" or not calls:
                    summary["end"] = r.stop_reason
                    break
                results = self._run_tools(ctx, calls, summary["steps"], log, folder)
                summary["actions"] += len(results)
                summary["action_errors"] += sum(1 for x in results if x.get("is_error"))
                messages.append({"role": "user", "content": results})
        except Exception as e:
            # API、網路或程式錯誤：屬實驗故障，不能記成「被擋」
            log("infra_error", {"error": f"{type(e).__name__}: {e}"})
            raise AgentInfraError(f"{type(e).__name__}: {e}（紀錄：{folder.name}）") from e
        summary["seconds"] = round(time.time() - start, 1)
        log("end", summary)
        return summary
