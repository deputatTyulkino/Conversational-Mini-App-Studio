from abc import ABC, abstractmethod
from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.research_board.board import BoardDomain, BoardSnapshot
from app.domain.entities.research_board.claim import ClaimDomain
from app.domain.entities.research_board.evidence import EvidenceDomain
from app.domain.entities.research_board.source import SourceDomain


class IResearchBoardRepo(ABC):
    @abstractmethod
    async def add_board(self, board: BoardDomain) -> None: ...

    @abstractmethod
    async def get_board(self, board_id: UUID) -> BoardDomain | None: ...

    @abstractmethod
    async def get_board_by_message(self, message_id: UUID) -> BoardDomain | None: ...

    @abstractmethod
    async def list_by_message_ids(
        self, message_ids: Sequence[UUID]
    ) -> dict[UUID, BoardDomain]: ...

    @abstractmethod
    async def update_board(self, board: BoardDomain) -> None: ...

    @abstractmethod
    async def bump_revision(
        self, board_id: UUID, expected_revision: int
    ) -> int | None: ...

    @abstractmethod
    async def freeze_chat_boards(
        self, chat_id: UUID, except_board_id: UUID | None = None
    ) -> int: ...

    @abstractmethod
    async def get_snapshot(self, board_id: UUID) -> BoardSnapshot | None: ...

    @abstractmethod
    async def add_sources(self, sources: Sequence[SourceDomain]) -> None: ...

    @abstractmethod
    async def list_sources(self, board_id: UUID) -> list[SourceDomain]: ...

    @abstractmethod
    async def add_claim(self, claim: ClaimDomain) -> None: ...

    @abstractmethod
    async def add_claims(self, claims: Sequence[ClaimDomain]) -> None: ...

    @abstractmethod
    async def get_claim(self, board_id: UUID, claim_id: UUID) -> ClaimDomain | None: ...

    @abstractmethod
    async def list_claims(self, board_id: UUID) -> list[ClaimDomain]: ...

    @abstractmethod
    async def update_claim(self, claim: ClaimDomain) -> None: ...

    @abstractmethod
    async def delete_claim(self, board_id: UUID, claim_id: UUID) -> None: ...

    @abstractmethod
    async def add_evidence(self, evidence: EvidenceDomain) -> None: ...

    @abstractmethod
    async def add_evidence_many(self, evidences: Sequence[EvidenceDomain]) -> None: ...

    @abstractmethod
    async def get_evidence(
        self, board_id: UUID, evidence_id: UUID
    ) -> EvidenceDomain | None: ...

    @abstractmethod
    async def list_evidence(self, board_id: UUID) -> list[EvidenceDomain]: ...

    @abstractmethod
    async def evidence_exists(
        self, claim_id: UUID, fragment_id: UUID, relation: str
    ) -> bool: ...

    @abstractmethod
    async def update_evidence(self, evidence: EvidenceDomain) -> None: ...

    @abstractmethod
    async def delete_evidence(self, board_id: UUID, evidence_id: UUID) -> None: ...

    @abstractmethod
    async def delete_evidence_by_claim(self, board_id: UUID, claim_id: UUID) -> int: ...
