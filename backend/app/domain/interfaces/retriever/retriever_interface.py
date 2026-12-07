from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from uuid import UUID

from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.retriever.retriever_dto import RankedHit


class IRetriever(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def index(
        self,
        fragments: Sequence[FragmentDomain],
        vectors: Mapping[UUID, list[float]] | None = None,
    ) -> None: ...

    @abstractmethod
    def search(self, query: str, top_k: int) -> list[RankedHit]: ...
