from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.common import utcnow
from app.domain.exceptions.research_board import BoardFrozenError, RevisionConflictError

from .enums import BoardStatus


@dataclass
class BoardDomain:
    id: UUID
    chat_id: UUID
    message_id: UUID
    status: BoardStatus = BoardStatus.ANALYZING
    revision: int = 1
    is_frozen: bool = False
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    def ensure_editable(self, expected_revision: int) -> None:
        if self.is_frozen:
            raise BoardFrozenError(self.id)
        if expected_revision != self.revision:
            raise RevisionConflictError(self.id, expected_revision, self.revision)

    def touch(self) -> None:
        self.revision += 1
        self.updated_at = utcnow()

    def freeze(self) -> None:
        self.is_frozen = True
        self.updated_at = utcnow()

    def mark_ready(self) -> None:
        self.status = BoardStatus.READY
        self.touch()

    def mark_failed(self) -> None:
        self.status = BoardStatus.FAILED
        self.touch()
