from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from app.domain.interfaces.rank_fusion.rank_fusion_dto import FusedHit
from app.domain.interfaces.retriever.retriever_dto import RankedHit


class IRankFusion(ABC):
    @abstractmethod
    def fuse(
        self, rankings: Mapping[str, Sequence[RankedHit]], top_k: int
    ) -> list[FusedHit]: ...
