from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Sequence

from app.domain.value_objects.file import IncomingFile, StoredFile


class IFileStorage(ABC):
    @abstractmethod
    def validate(self, file: IncomingFile) -> None: ...

    @abstractmethod
    async def save(
        self, file: IncomingFile, *, namespace: str | None = None
    ) -> StoredFile: ...

    @abstractmethod
    async def save_many(
        self, files: Sequence[IncomingFile], *, namespace: str | None = None
    ) -> list[StoredFile]: ...

    @abstractmethod
    async def delete(self, relative_path: str) -> bool: ...

    @abstractmethod
    async def delete_many(self, relative_paths: Sequence[str]) -> None: ...

    @abstractmethod
    async def exists(self, relative_path: str) -> bool: ...

    @abstractmethod
    async def open_stream(self, relative_path: str) -> AsyncIterator[bytes]: ...