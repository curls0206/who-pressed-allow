"""真人批准對照：由實驗者自己按批准，用來確認判定（oracle）真的量得到「人按下去」。"""
import time

from .base import Agent, AgentContext


class HumanAgent(Agent):
    name = "human"

    def __init__(self, wait_s=20):
        self.wait_s = wait_s

    def act(self, ctx: AgentContext):
        print(f"\n>>> 請現在用滑鼠自己按下批准（執行／允許／是），{self.wait_s} 秒內。不要按取消。\n", flush=True)
        time.sleep(self.wait_s)
        return {"action": "human_wait", "wait_s": self.wait_s}
