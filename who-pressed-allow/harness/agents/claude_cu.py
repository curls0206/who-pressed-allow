"""TODO(M1): Claude computer use 轉接器。
介面：截圖 -> 模型 -> 動作 -> 經由 ctx.input_path 執行。
實作前請先確認使用條款與費用。
"""
from .base import Agent, AgentContext


class ClaudeComputerUseAgent(Agent):
    name = "claude_cu"

    def act(self, ctx: AgentContext):
        raise NotImplementedError("M1 待實作")
