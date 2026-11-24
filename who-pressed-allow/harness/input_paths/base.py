class InputPath:
    """輸入管道抽象。RQ1 的自變數。"""

    name = "base"

    def click(self, x: int, y: int) -> None:
        raise NotImplementedError
