from typing import Any


class AnalysisError(Exception):
    pass


class InvalidAppParamsError(Exception):
    def __init__(self, errors: list[dict[str, Any]]):
        self.errors = errors
        super().__init__("; ".join(str(e.get("message", "")) for e in errors))
