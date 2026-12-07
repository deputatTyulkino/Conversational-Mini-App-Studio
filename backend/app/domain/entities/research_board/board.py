from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.common import utcnow
from app.domain.entities.research_board.claim import ClaimDomain
from app.domain.entities.research_board.evidence import EvidenceDomain
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.entities.research_board.source import SourceDomain
from app.domain.exceptions.research_board import (
    BoardFrozenError,
    BoardNotReadyError,
    RevisionConflictError,
)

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

    @classmethod
    def create(cls, id: UUID, chat_id: UUID, message_id: UUID) -> "BoardDomain":
        return cls(id=id, chat_id=chat_id, message_id=message_id)

    def ensure_editable(self, expected_revision: int) -> None:
        if self.is_frozen:
            raise BoardFrozenError(self.id)
        if self.status is not BoardStatus.READY:
            raise BoardNotReadyError(self.id, self.status)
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


@dataclass(frozen=True)
class BoardSnapshot:
    board: BoardDomain
    sources: list[SourceDomain]
    claims: list[ClaimDomain]
    evidence: list[EvidenceDomain]
    fragments: list[FragmentDomain]
