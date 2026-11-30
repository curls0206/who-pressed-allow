class InputPath:
    """輸入管道抽象。RQ1 的自變數。"""

    name = "base"

    def click(self, x: int, y: int) -> None:
        raise NotImplementedError


class InputUnavailable(Exception):
    """輸入管道本身沒運作（例如主機端未回應）；屬實驗故障，不算被擋。"""


class AgentInfraError(Exception):
    """agent 端的 API、網路或程式故障；屬實驗故障，不算被擋。"""


class TargetNotFound(Exception):
    """輸入管道找不到可操作的目標（與「輸入被阻擋」分開記錄）。"""
