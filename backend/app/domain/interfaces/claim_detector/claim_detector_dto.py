from dataclasses import dataclass

from app.domain.entities.research_board.fragment import FragmentDomain


@dataclass(frozen=True)
class ClaimCandidate:
    fragment: FragmentDomain
    confidence: float
