from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.common import utcnow

from .enums import Origin, ReviewStatus


@dataclass
class ClaimDomain:
    id: UUID
    board_id: UUID
    text: str
    origin: Origin
    status: ReviewStatus
    fragment_id: UUID | None = None
    start: int | None = None
    end: int | None = None
    confidence: float | None = None
    produced_by: str | None = None
    created_at: datetime = field(default_factory=utcnow)

    def accept(self) -> None:
        self.status = ReviewStatus.ACCEPTED

    def reject(self) -> None:
        self.status = ReviewStatus.REJECTED
