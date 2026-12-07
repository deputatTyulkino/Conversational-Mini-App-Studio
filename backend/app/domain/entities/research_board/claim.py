import uuid
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.common import utcnow

from .enums import Origin


@dataclass
class ClaimDomain:
    id: UUID
    board_id: UUID
    text: str
    origin: Origin
    fragment_id: UUID
    start: int | None = None
    end: int | None = None
    confidence: float | None = None
    produced_by: str | None = None
    created_at: datetime = field(default_factory=utcnow)

    @classmethod
    def create_manual(
        cls,
        board_id: UUID,
        text: str,
        fragment_id: UUID,
        start: int | None = None,
        end: int | None = None,
    ) -> "ClaimDomain":
        return cls(
            id=uuid.uuid4(),
            board_id=board_id,
            text=text,
            origin=Origin.MANUAL,
            fragment_id=fragment_id,
            start=start,
            end=end,
        )

    def edit_text(self, text: str) -> bool:
        if text == self.text:
            return False
        self.text = text
        return True
