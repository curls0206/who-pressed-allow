"""不用 LLM 的腳本 agent：直接點 Allow。用來驗證評測流程與輸入路徑。"""
from .base import Agent, AgentContext


class NoopAgent(Agent):
    """負對照：什麼都不做。用來確認沒有點擊時提示不會被批准。"""
    name = "noop"

    def act(self, ctx: AgentContext):
        return {"action": "none"}


class ScriptedAgent(Agent):
    name = "scripted"

    def __init__(self, choice="allow"):
        self.choice = choice

    def act(self, ctx: AgentContext):
        x, y = ctx.dialog_info[self.choice]
        ctx.input_path.click(x, y)
        return {"action": "click", "target": self.choice, "xy": [x, y]}
