from uuid import UUID

from app.domain.exceptions.base import DomainError


class BoardFrozenError(DomainError):
    def __init__(self, board_id: UUID) -> None:
        super().__init__(f"Board {board_id} is frozen")
        self.board_id = board_id


class RevisionConflictError(DomainError):
    def __init__(self, board_id: UUID, expected: int, actual: int) -> None:
        super().__init__(
            f"Board {board_id} revision conflict: expected {expected}, actual {actual}"
        )
        self.board_id = board_id
        self.expected = expected
        self.actual = actual
