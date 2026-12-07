from abc import ABC, abstractmethod
from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.research_board.fragment import FragmentDomain


class IResearchFragmentRepo(ABC):
    @abstractmethod
    async def add_many(self, fragments: Sequence[FragmentDomain]) -> None: ...

    @abstractmethod
    async def get_many(self, fragment_ids: Sequence[UUID]) -> list[FragmentDomain]: ...

    @abstractmethod
    async def list_by_source(
        self, source_id: UUID, offset: int, limit: int
    ) -> list[FragmentDomain]: ...

    @abstractmethod
    async def list_by_sources(
        self, source_ids: Sequence[UUID]
    ) -> list[FragmentDomain]: ...

    @abstractmethod
    async def count_by_source(self, source_id: UUID) -> int | None: ...

    @abstractmethod
    async def save_embeddings(
        self, items: Sequence[tuple[UUID, list[float]]], model: str
    ) -> None: ...

    @abstractmethod
    async def get_embeddings(
        self, source_ids: Sequence[UUID]
    ) -> dict[UUID, list[float]]: ...
