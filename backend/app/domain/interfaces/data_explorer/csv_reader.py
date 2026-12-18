from abc import ABC, abstractmethod

from app.domain.entities.data_explorer.table import Table


class ICsvReader(ABC):
    @abstractmethod
    def read(self, content: bytes) -> Table: ...
