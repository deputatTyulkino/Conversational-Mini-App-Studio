from abc import ABC, abstractmethod

from app.domain.interfaces.documents.documents_dto import ParsedBlock


class IDocumentReader(ABC):
    @abstractmethod
    def supports(self, extension: str) -> bool: ...

    @abstractmethod
    def read(self, content: bytes) -> list[ParsedBlock]: ...
