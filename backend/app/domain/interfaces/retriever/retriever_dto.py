from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class RankedHit:
    fragment_id: UUID
    score: float
