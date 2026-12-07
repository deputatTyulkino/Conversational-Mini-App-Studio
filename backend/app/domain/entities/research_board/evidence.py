import uuid
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.common import utcnow

from .enums import EvidenceRelation, Origin, ReviewStatus


@dataclass
class EvidenceDomain:
    id: UUID
    board_id: UUID
    claim_id: UUID
    fragment_id: UUID
    relation: EvidenceRelation
    origin: Origin
    status: ReviewStatus
    confidence: float | None = None
    scores: dict[str, float] = field(default_factory=dict)
    produced_by: str | None = None
    created_at: datetime = field(default_factory=utcnow)

    @classmethod
    def create_manual(
        cls,
        board_id: UUID,
        claim_id: UUID,
        fragment_id: UUID,
        relation: EvidenceRelation,
    ) -> "EvidenceDomain":
        return cls(
            id=uuid.uuid4(),
            board_id=board_id,
            claim_id=claim_id,
            fragment_id=fragment_id,
            relation=relation,
            origin=Origin.MANUAL,
            status=ReviewStatus.ACCEPTED,
        )

    def accept(self) -> None:
        self.status = ReviewStatus.ACCEPTED

    def reject(self) -> None:
        self.status = ReviewStatus.REJECTED
