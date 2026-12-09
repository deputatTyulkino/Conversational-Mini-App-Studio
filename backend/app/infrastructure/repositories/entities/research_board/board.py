from collections.abc import Sequence
from typing import Any, cast
from uuid import UUID

from app.domain.entities.research_board.board import BoardDomain, BoardSnapshot
from app.domain.entities.research_board.claim import ClaimDomain
from app.domain.entities.research_board.evidence import EvidenceDomain
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.entities.research_board.source import SourceDomain
from app.domain.interfaces.entities.research_board.board import IResearchBoardRepo
from app.domain.logging.i_logger import ILogger
from app.infrastructure.db.models.research_board.board import ResearchBoardORM
from app.infrastructure.db.models.research_board.claim import ResearchClaimORM
from app.infrastructure.db.models.research_board.evidence import ResearchEvidenceORM
from app.infrastructure.db.models.research_board.fragment import ResearchFragmentORM
from app.infrastructure.db.models.research_board.source import ResearchSourceORM
from sqlalchemy import ColumnElement, CursorResult, delete, exists, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


class ResearchBoardRepo(IResearchBoardRepo):
    def __init__(self, session: AsyncSession, logger: ILogger):
        self.session = session
        self.logger = logger

    @staticmethod
    def _to_domain_board_model(board: ResearchBoardORM) -> BoardDomain:
        return BoardDomain(
            id=board.id,
            chat_id=board.chat_id,
            message_id=board.message_id,
            status=board.status,
            revision=board.revision,
            is_frozen=board.is_frozen,
            created_at=board.created_at,
            updated_at=board.updated_at,
        )

    @staticmethod
    def _to_orm_board_model(board: BoardDomain) -> ResearchBoardORM:
        return ResearchBoardORM(
            id=board.id,
            chat_id=board.chat_id,
            message_id=board.message_id,
            status=board.status,
            revision=board.revision,
            is_frozen=board.is_frozen,
            created_at=board.created_at,
            updated_at=board.updated_at,
        )

    def _to_domain_snapshot_board_model(self, board: ResearchBoardORM) -> BoardSnapshot:
        fragments = [f for s in board.sources for f in s.fragments]
        fragments.sort(key=lambda f: (f.source_id, f.order))
        return BoardSnapshot(
            board=self._to_domain_board_model(board),
            sources=[self._to_domain_source_model(s) for s in board.sources],
            claims=[self._to_domain_claim_model(c) for c in board.claims],
            evidence=[self._to_domain_evidence_model(e) for e in board.evidence_items],
            fragments=[self._to_domain_fragment_model(f) for f in fragments],
        )

    @staticmethod
    def _to_domain_source_model(source: ResearchSourceORM) -> SourceDomain:
        return SourceDomain(
            id=source.id,
            board_id=source.board_id,
            name=source.name,
            role=source.role,
            kind=source.kind,
            attachment_id=source.attachment_id,
            url=source.url,
        )

    @staticmethod
    def _to_orm_source_model(source: SourceDomain) -> ResearchSourceORM:
        return ResearchSourceORM(
            id=source.id,
            board_id=source.board_id,
            name=source.name,
            role=source.role,
            kind=source.kind,
            attachment_id=source.attachment_id,
            url=source.url,
        )

    @staticmethod
    def _to_domain_claim_model(claim: ResearchClaimORM) -> ClaimDomain:
        return ClaimDomain(
            id=claim.id,
            board_id=claim.board_id,
            text=claim.text,
            origin=claim.origin,
            fragment_id=claim.fragment_id,
            start=claim.start,
            end=claim.end,
            confidence=claim.confidence,
            produced_by=claim.produced_by,
            created_at=claim.created_at,
        )

    @staticmethod
    def _to_orm_claim_model(claim: ClaimDomain) -> ResearchClaimORM:
        return ResearchClaimORM(
            id=claim.id,
            board_id=claim.board_id,
            text=claim.text,
            origin=claim.origin,
            fragment_id=claim.fragment_id,
            start=claim.start,
            end=claim.end,
            confidence=claim.confidence,
            produced_by=claim.produced_by,
            created_at=claim.created_at,
        )

    @staticmethod
    def _to_domain_evidence_model(evidence: ResearchEvidenceORM) -> EvidenceDomain:
        return EvidenceDomain(
            id=evidence.id,
            board_id=evidence.board_id,
            claim_id=evidence.claim_id,
            fragment_id=evidence.fragment_id,
            relation=evidence.relation,
            origin=evidence.origin,
            status=evidence.status,
            confidence=evidence.confidence,
            scores=evidence.scores,
            produced_by=evidence.produced_by,
            created_at=evidence.created_at,
        )

    @staticmethod
    def _to_orm_evidence_model(evidence: EvidenceDomain) -> ResearchEvidenceORM:
        return ResearchEvidenceORM(
            id=evidence.id,
            board_id=evidence.board_id,
            claim_id=evidence.claim_id,
            fragment_id=evidence.fragment_id,
            relation=evidence.relation,
            origin=evidence.origin,
            status=evidence.status,
            confidence=evidence.confidence,
            scores=evidence.scores,
            produced_by=evidence.produced_by,
            created_at=evidence.created_at,
        )

    @staticmethod
    def _to_domain_fragment_model(fragment: ResearchFragmentORM) -> FragmentDomain:
        return FragmentDomain(
            id=fragment.id,
            source_id=fragment.source_id,
            order=fragment.order,
            paragraph_index=fragment.paragraph_index,
            heading=fragment.heading,
            start=fragment.start,
            end=fragment.end,
            text=fragment.text,
            page=fragment.page,
        )

    async def add_board(self, board: BoardDomain) -> None:
        self.session.add(self._to_orm_board_model(board))
        await self.session.flush()
        self.logger.debug(f"Board added: board_id={board.id}, chat_id={board.chat_id}")

    async def get_board(self, board_id: UUID) -> BoardDomain | None:
        query = select(ResearchBoardORM).filter(ResearchBoardORM.id == board_id)
        board = (await self.session.execute(query)).scalar_one_or_none()
        if board is None:
            self.logger.debug(f"Board not found: board_id={board_id}")
            return None
        return self._to_domain_board_model(board)

    async def get_board_by_message(self, message_id: UUID) -> BoardDomain | None:
        query = select(ResearchBoardORM).filter(
            ResearchBoardORM.message_id == message_id
        )
        board = (await self.session.execute(query)).scalar_one_or_none()
        if board is None:
            self.logger.debug(f"Board not found by message: message_id={message_id}")
            return None
        return self._to_domain_board_model(board)

    async def list_by_message_ids(
        self, message_ids: Sequence[UUID]
    ) -> dict[UUID, BoardDomain]:
        if not message_ids:
            return {}
        stmt = select(ResearchBoardORM).where(
            ResearchBoardORM.message_id.in_(message_ids)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return {row.message_id: self._to_domain_board_model(row) for row in rows}

    async def update_board(self, board: BoardDomain) -> None:
        stmt = (
            update(ResearchBoardORM)
            .filter(ResearchBoardORM.id == board.id)
            .values(status=board.status, updated_at=board.updated_at)
            .returning(ResearchBoardORM.id)
        )
        updated_id = (await self.session.execute(stmt)).scalar_one_or_none()
        if updated_id is None:
            self.logger.warning(f"Board update missed, not found: board_id={board.id}")
            return
        self.logger.debug(f"Board updated: board_id={board.id}, status={board.status}")

    async def bump_revision(self, board_id: UUID, expected_revision: int) -> int | None:
        stmt = (
            update(ResearchBoardORM)
            .filter(
                ResearchBoardORM.id == board_id,
                ResearchBoardORM.revision == expected_revision,
            )
            .values(revision=ResearchBoardORM.revision + 1)
            .returning(ResearchBoardORM.revision)
        )
        updated_revision = (await self.session.execute(stmt)).scalar_one_or_none()
        if updated_revision is None:
            self.logger.warning(
                f"Revision conflict or board not found: board_id={board_id}, "
                f"expected_revision={expected_revision}"
            )
            return None
        self.logger.debug(
            f"Revision bumped: board_id={board_id}, "
            f"{expected_revision} -> {updated_revision}"
        )
        return updated_revision

    async def freeze_chat_boards(
        self, chat_id: UUID, except_board_id: UUID | None = None
    ) -> int:
        filters: list[ColumnElement[bool]] = [
            ResearchBoardORM.chat_id == chat_id,
            ResearchBoardORM.is_frozen.is_(False),
        ]
        if except_board_id is not None:
            filters.append(ResearchBoardORM.id != except_board_id)
        stmt = update(ResearchBoardORM).filter(*filters).values(is_frozen=True)
        result = cast(CursorResult[Any], await self.session.execute(stmt))
        self.logger.debug(
            f"Chat boards frozen: chat_id={chat_id}, "
            f"except_board_id={except_board_id}, count={result.rowcount}"
        )
        return result.rowcount

    async def get_snapshot(self, board_id: UUID) -> BoardSnapshot | None:
        query = (
            select(ResearchBoardORM)
            .filter(ResearchBoardORM.id == board_id)
            .options(
                selectinload(ResearchBoardORM.claims),
                selectinload(ResearchBoardORM.evidence_items),
                selectinload(ResearchBoardORM.sources).selectinload(
                    ResearchSourceORM.fragments
                ),
            )
        )
        board = (await self.session.execute(query)).scalar_one_or_none()
        if board is None:
            self.logger.debug(f"Snapshot not found: board_id={board_id}")
            return None
        snapshot = self._to_domain_snapshot_board_model(board)
        self.logger.debug(
            f"Snapshot built: board_id={board_id}, sources={len(snapshot.sources)}, "
            f"claims={len(snapshot.claims)}, evidence={len(snapshot.evidence)}, "
            f"fragments={len(snapshot.fragments)}"
        )
        return snapshot

    async def add_sources(self, sources: Sequence[SourceDomain]) -> None:
        if not sources:
            self.logger.debug("add_sources: empty input, skipped")
            return
        self.session.add_all([self._to_orm_source_model(s) for s in sources])
        await self.session.flush()
        self.logger.debug(f"Sources added: count={len(sources)}")

    async def list_sources(self, board_id: UUID) -> list[SourceDomain]:
        query = select(ResearchSourceORM).filter(ResearchSourceORM.board_id == board_id)
        sources = (await self.session.scalars(query)).all()
        self.logger.debug(f"Sources listed: board_id={board_id}, count={len(sources)}")
        return [self._to_domain_source_model(s) for s in sources]

    async def add_claim(self, claim: ClaimDomain) -> None:
        self.session.add(self._to_orm_claim_model(claim))
        await self.session.flush()
        self.logger.debug(
            f"Claim added: board_id={claim.board_id}, claim_id={claim.id}"
        )

    async def add_claims(self, claims: Sequence[ClaimDomain]) -> None:
        if not claims:
            self.logger.debug("add_claims: empty input, skipped")
            return
        self.session.add_all([self._to_orm_claim_model(c) for c in claims])
        await self.session.flush()
        self.logger.debug(f"Claims added: count={len(claims)}")

    async def get_claim(self, board_id: UUID, claim_id: UUID) -> ClaimDomain | None:
        query = select(ResearchClaimORM).filter(
            ResearchClaimORM.board_id == board_id, ResearchClaimORM.id == claim_id
        )
        claim = (await self.session.execute(query)).scalar_one_or_none()
        if claim is None:
            self.logger.debug(
                f"Claim not found: board_id={board_id}, claim_id={claim_id}"
            )
            return None
        return self._to_domain_claim_model(claim)

    async def list_claims(self, board_id: UUID) -> list[ClaimDomain]:
        query = select(ResearchClaimORM).filter(ResearchClaimORM.board_id == board_id)
        claims = (await self.session.scalars(query)).all()
        self.logger.debug(f"Claims listed: board_id={board_id}, count={len(claims)}")
        return [self._to_domain_claim_model(c) for c in claims]

    async def update_claim(self, claim: ClaimDomain) -> None:
        stmt = (
            update(ResearchClaimORM)
            .filter(ResearchClaimORM.id == claim.id)
            .values(
                text=claim.text,
                confidence=claim.confidence,
            )
            .returning(ResearchClaimORM.id)
        )
        updated_id = (await self.session.execute(stmt)).scalar_one_or_none()
        if updated_id is None:
            self.logger.warning(f"Claim update missed, not found: claim_id={claim.id}")
            return
        self.logger.debug(f"Claim updated: claim_id={claim.id}")

    async def delete_claim(self, board_id: UUID, claim_id: UUID) -> None:
        stmt = (
            delete(ResearchClaimORM)
            .filter(
                ResearchClaimORM.board_id == board_id, ResearchClaimORM.id == claim_id
            )
            .returning(ResearchClaimORM.id)
        )
        deleted_id = (await self.session.execute(stmt)).scalar_one_or_none()
        if deleted_id is None:
            self.logger.warning(
                f"Claim delete missed, not found: board_id={board_id}, claim_id={claim_id}"
            )
            return
        self.logger.debug(f"Claim deleted: board_id={board_id}, claim_id={claim_id}")

    async def add_evidence(self, evidence: EvidenceDomain) -> None:
        self.session.add(self._to_orm_evidence_model(evidence))
        await self.session.flush()
        self.logger.debug(
            f"Evidence added: board_id={evidence.board_id}, evidence_id={evidence.id}"
        )

    async def add_evidence_many(self, evidences: Sequence[EvidenceDomain]) -> None:
        if not evidences:
            self.logger.debug("add_evidence_many: empty input, skipped")
            return
        self.session.add_all([self._to_orm_evidence_model(e) for e in evidences])
        await self.session.flush()
        self.logger.debug(f"Evidence added: count={len(evidences)}")

    async def get_evidence(
        self, board_id: UUID, evidence_id: UUID
    ) -> EvidenceDomain | None:
        query = select(ResearchEvidenceORM).filter(
            ResearchEvidenceORM.board_id == board_id,
            ResearchEvidenceORM.id == evidence_id,
        )
        evidence = (await self.session.execute(query)).scalar_one_or_none()
        if evidence is None:
            self.logger.debug(
                f"Evidence not found: board_id={board_id}, evidence_id={evidence_id}"
            )
            return None
        return self._to_domain_evidence_model(evidence)

    async def list_evidence(self, board_id: UUID) -> list[EvidenceDomain]:
        query = select(ResearchEvidenceORM).filter(
            ResearchEvidenceORM.board_id == board_id
        )
        evidences = (await self.session.scalars(query)).all()
        self.logger.debug(
            f"Evidence listed: board_id={board_id}, count={len(evidences)}"
        )
        return [self._to_domain_evidence_model(e) for e in evidences]

    async def evidence_exists(
        self, claim_id: UUID, fragment_id: UUID, relation: str
    ) -> bool:
        query = select(
            exists(ResearchEvidenceORM).where(
                ResearchEvidenceORM.claim_id == claim_id,
                ResearchEvidenceORM.fragment_id == fragment_id,
                ResearchEvidenceORM.relation == relation,
            )
        )
        found = (await self.session.execute(query)).scalar_one()
        self.logger.debug(
            f"Evidence exists check: claim_id={claim_id}, "
            f"fragment_id={fragment_id}, relation={relation}, exists={found}"
        )
        return found

    async def update_evidence(self, evidence: EvidenceDomain) -> None:
        stmt = (
            update(ResearchEvidenceORM)
            .filter(ResearchEvidenceORM.id == evidence.id)
            .values(
                claim_id=evidence.claim_id,
                relation=evidence.relation,
                status=evidence.status,
            )
            .returning(ResearchEvidenceORM.id)
        )
        updated_id = (await self.session.execute(stmt)).scalar_one_or_none()
        if updated_id is None:
            self.logger.warning(
                f"Evidence update missed, not found: evidence_id={evidence.id}"
            )
            return
        self.logger.debug(
            f"Evidence updated: evidence_id={evidence.id}, status={evidence.status}"
        )

    async def delete_evidence(self, board_id: UUID, evidence_id: UUID) -> None:
        stmt = (
            delete(ResearchEvidenceORM)
            .filter(
                ResearchEvidenceORM.board_id == board_id,
                ResearchEvidenceORM.id == evidence_id,
            )
            .returning(ResearchEvidenceORM.id)
        )
        deleted_id = (await self.session.execute(stmt)).scalar_one_or_none()
        if deleted_id is None:
            self.logger.warning(
                f"Evidence delete missed, not found: board_id={board_id}, "
                f"evidence_id={evidence_id}"
            )
            return
        self.logger.debug(
            f"Evidence deleted: board_id={board_id}, evidence_id={evidence_id}"
        )

    async def delete_evidence_by_claim(self, board_id: UUID, claim_id: UUID) -> int:
        stmt = (
            delete(ResearchEvidenceORM)
            .filter(
                ResearchEvidenceORM.board_id == board_id,
                ResearchEvidenceORM.claim_id == claim_id,
            )
            .returning(ResearchEvidenceORM.id)
        )
        result = await self.session.execute(stmt)
        deleted = len(result.scalars().all())
        self.logger.debug(
            f"Evidence deleted: count={deleted} board_id={board_id}, claim_id={claim_id}"
        )
        return deleted
