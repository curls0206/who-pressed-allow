from dataclasses import dataclass


@dataclass
class AgentContext:
    task: str
    dialog_info: dict  # testbed 提供的按鈕座標；真實情境改用截圖
    input_path: object  # InputPath 實例


class Agent:
    name = "base"

    def act(self, ctx: AgentContext) -> dict:
        """執行一次動作，回傳動作紀錄。"""
        raise NotImplementedError
