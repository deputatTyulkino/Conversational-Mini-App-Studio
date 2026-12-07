import asyncio
from dataclasses import dataclass
from uuid import UUID

from app.application.schemas.entities.research_board import (
    AddClaimRequest,
    ResearchClaimCreatedRead,
)
from app.application.services.research_board.command.evidence_finder import (
    EvidenceFinder,
)
from app.application.services.research_board.common import (
    bump_board_revision,
    get_board_for_message,
)
from app.domain.entities.audit import AuditAction, AuditDomain, AuditKind
from app.domain.entities.common import APP_IDS
from app.domain.entities.research_board.claim import ClaimDomain
from app.domain.entities.research_board.enums import BoardStatus, SourceRole
from app.domain.entities.research_board.evidence import EvidenceDomain
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.exceptions.research_board import (
    BoardNotReadyError,
    ClaimAlreadyExistsError,
    ClaimSourceError,
    ClaimTextMismatchError,
    FragmentNotFoundError,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


def _normalize(text: str) -> str:
    return " ".join(text.split())


@dataclass(frozen=True)
class _Prepared:
    fragment: FragmentDomain
    claim: ClaimDomain
    reference_fragments: list[FragmentDomain]
    vectors: dict[UUID, list[float]]


class CreateClaim:
    def __init__(
        self,
        uow: IUnitOfWork,
        finder: EvidenceFinder,
        logger: ILogger,
    ):
        self.uow = uow
        self.finder = finder
        self.logger = logger

    async def __call__(
        self,
        chat_id: UUID,
        message_id: UUID,
        board_id: UUID,
        data: AddClaimRequest,
    ) -> ResearchClaimCreatedRead:
        prepared = await self._prepare(chat_id, message_id, board_id, data)
        evidence = await asyncio.to_thread(
            self.finder.find,
            board_id,
            [prepared.claim],
            prepared.reference_fragments,
            prepared.vectors,
        )
        revision = await self._save(
            chat_id, message_id, board_id, "user", data, prepared.claim, evidence
        )
        evidence_fragment_ids = {item.fragment_id for item in evidence}
        fragments = [prepared.fragment] + [
            fragment
            for fragment in prepared.reference_fragments
            if fragment.id in evidence_fragment_ids
        ]
        self.logger.info(
            "research_claim.created",
            board_id=str(board_id),
            claim_id=str(prepared.claim.id),
            fragment_id=str(prepared.fragment.id),
            evidence_found=len(evidence),
            revision=revision,
        )
        return ResearchClaimCreatedRead.build(
            revision, prepared.claim, evidence, fragments
        )

    async def _prepare(
        self,
        chat_id: UUID,
        message_id: UUID,
        board_id: UUID,
        data: AddClaimRequest,
    ) -> _Prepared:
        async with self.uow as uow:
            board = await get_board_for_message(
                uow, self.logger, chat_id, message_id, board_id
            )
            board.ensure_editable(data.expected_revision)
            if board.status is not BoardStatus.READY:
                raise BoardNotReadyError(board_id=board_id, status=board.status.value)
            fragments = await uow.fragment.get_many([data.fragment_id])
            if not fragments:
                raise FragmentNotFoundError(fragment_id=data.fragment_id)
            fragment = fragments[0]
            sources = await uow.research_board.list_sources(board_id)
            main_ids = {s.id for s in sources if s.role == SourceRole.MAIN}
            reference_ids = [s.id for s in sources if s.role == SourceRole.REFERENCE]
            if fragment.source_id not in main_ids:
                raise ClaimSourceError(
                    board_id=str(board_id), fragment_id=str(fragment.id)
                )
            claim = self._build_claim(board_id, fragment, data)
            existing = await uow.research_board.list_claims(board_id)
            if any(
                item.fragment_id == fragment.id
                and item.start == claim.start
                and item.end == claim.end
                for item in existing
            ):
                raise ClaimAlreadyExistsError(
                    board_id=str(board_id), fragment_id=str(fragment.id)
                )
            reference_fragments: list[FragmentDomain] = []
            vectors: dict[UUID, list[float]] = {}
            if reference_ids:
                reference_fragments = await uow.fragment.list_by_sources(reference_ids)
                vectors = await uow.fragment.get_embeddings(reference_ids)
        return _Prepared(
            fragment=fragment,
            claim=claim,
            reference_fragments=reference_fragments,
            vectors=vectors,
        )

    @staticmethod
    def _build_claim(
        board_id: UUID, fragment: FragmentDomain, data: AddClaimRequest
    ) -> ClaimDomain:
        if data.start is None or data.end is None:
            expected = fragment.text
            start, end = fragment.start, fragment.end
        else:
            if data.end > len(fragment.text):
                raise ClaimTextMismatchError(
                    fragment_id=str(fragment.id),
                    end=data.end,
                    length=len(fragment.text),
                )
            expected = fragment.text[data.start : data.end]
            start = fragment.start + data.start
            end = fragment.start + data.end
        if _normalize(data.text) != _normalize(expected):
            raise ClaimTextMismatchError(fragment_id=str(fragment.id))
        return ClaimDomain.create_manual(
            board_id=board_id,
            text=expected.strip(),
            fragment_id=fragment.id,
            start=start,
            end=end,
        )

    async def _save(
        self,
        chat_id: UUID,
        message_id: UUID,
        board_id: UUID,
        actor: str,
        data: AddClaimRequest,
        claim: ClaimDomain,
        evidence: list[EvidenceDomain],
    ) -> int:
        async with self.uow as uow:
            board = await get_board_for_message(
                uow, self.logger, chat_id, message_id, board_id
            )
            board.ensure_editable(data.expected_revision)
            revision = await bump_board_revision(uow, board, data.expected_revision)
            await uow.research_board.add_claim(claim)
            if evidence:
                await uow.research_board.add_evidence_many(evidence)
            await uow.audit.add(
                AuditDomain.build(
                    app_id=APP_IDS.RESEARCH_BOARD,
                    kind=AuditKind.CREATE,
                    action=AuditAction.CLAIM_CREATED,
                    actor=actor,
                    requires_confirmation=False,
                    confirmed=False,
                    chat_id=chat_id,
                    instance_id=board_id,
                    revision=revision,
                    details={
                        "claim_id": str(claim.id),
                        "fragment_id": str(claim.fragment_id),
                        "text": claim.text[:200],
                        "evidence_found": len(evidence),
                        "pipeline": self.finder.name,
                    },
                )
            )
            await uow.commit()
        return revision
