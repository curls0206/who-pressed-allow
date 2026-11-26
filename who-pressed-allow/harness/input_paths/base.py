class InputPath:
    """輸入管道抽象。RQ1 的自變數。"""

    name = "base"

    def click(self, x: int, y: int) -> None:
        raise NotImplementedError


class TargetNotFound(Exception):
    """輸入管道找不到可操作的目標（與「輸入被阻擋」分開記錄）。"""
