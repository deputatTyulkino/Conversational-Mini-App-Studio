from abc import ABC, abstractmethod
from collections.abc import Sequence

from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.claim_detector.claim_detector_dto import ClaimCandidate


class IClaimDetector(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def detect(self, fragments: Sequence[FragmentDomain]) -> list[ClaimCandidate]: ...
