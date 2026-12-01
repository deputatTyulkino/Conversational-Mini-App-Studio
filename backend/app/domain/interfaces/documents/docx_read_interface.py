from abc import ABC, abstractmethod
from typing import Any


class IDocxRead(ABC):
    @abstractmethod
    def read_docx(self, path: str) -> list[dict[str, Any]]: ...
