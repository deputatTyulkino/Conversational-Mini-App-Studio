from dataclasses import dataclass, field

from app.domain.entities.research_board.enums import EvidenceRelation


@dataclass(frozen=True)
class RelationPair:
    premise: str
    hypothesis: str


@dataclass(frozen=True)
class RelationPrediction:
    relation: EvidenceRelation | None
    confidence: float
    probabilities: dict[str, float] = field(default_factory=dict)
