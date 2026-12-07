from abc import ABC, abstractmethod
from collections.abc import Sequence

from app.domain.entities.research_board.fragment import FragmentDomain


class IEvidenceSelector(ABC):
    @abstractmethod
    def select(self, fragments: Sequence[FragmentDomain]) -> list[FragmentDomain]: ...
