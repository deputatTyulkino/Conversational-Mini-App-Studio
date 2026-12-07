from dataclasses import dataclass, field
from uuid import UUID


@dataclass(frozen=True)
class FusedHit:
    fragment_id: UUID
    score: float
    scores: dict[str, float] = field(default_factory=dict)
