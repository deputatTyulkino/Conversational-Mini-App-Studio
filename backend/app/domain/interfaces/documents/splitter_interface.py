from abc import ABC, abstractmethod
from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.documents.documents_dto import ParsedBlock


class IFragmentSplitter(ABC):
    @abstractmethod
    def split(
        self, source_id: UUID, blocks: Sequence[ParsedBlock]
    ) -> list[FragmentDomain]: ...
