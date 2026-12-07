from uuid import UUID

from app.application.schemas.entities.research_board import (
    DeleteClaimCommand,
    ResearchBoardRevisionRead,
)
from app.application.services.research_board.common import (
    bump_board_revision,
    get_board_for_message,
)
from app.domain.entities.audit import AuditAction, AuditDomain, AuditKind
from app.domain.entities.common import APP_IDS
from app.domain.exceptions.audit import ConfirmationRequiredError
from app.domain.exceptions.research_board import ClaimNotFoundError
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class DeleteClaim:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.uow = uow
        self.logger = logger

    async def __call__(
        self,
        chat_id: UUID,
        message_id: UUID,
        board_id: UUID,
        claim_id: UUID,
        data: DeleteClaimCommand,
    ) -> ResearchBoardRevisionRead:
        async with self.uow as uow:
            board = await get_board_for_message(
                uow, self.logger, chat_id, message_id, board_id
            )
            board.ensure_editable(data.expected_revision)
            claim = await uow.research_board.get_claim(board_id, claim_id)
            if claim is None:
                raise ClaimNotFoundError(claim_id)
            if not data.confirmed:
                raise ConfirmationRequiredError()
            revision = await bump_board_revision(uow, board, data.expected_revision)
            evidence_deleted = await uow.research_board.delete_evidence_by_claim(
                board_id, claim.id
            )
            await uow.research_board.delete_claim(board_id, claim.id)
            await uow.audit.add(
                AuditDomain.build(
                    app_id=APP_IDS.RESEARCH_BOARD,
                    kind=AuditKind.DELETE,
                    action=AuditAction.CLAIM_DELETED,
                    actor="user",
                    requires_confirmation=True,
                    confirmed=data.confirmed,
                    chat_id=chat_id,
                    instance_id=board_id,
                    revision=revision,
                    details={
                        "claim_id": str(claim_id),
                        "text": claim.text[:200],
                        "origin": claim.origin.value,
                        "fragment_id": (
                            str(claim.fragment_id) if claim.fragment_id else None
                        ),
                        "evidence_deleted": evidence_deleted,
                    },
                )
            )
            await uow.commit()
        self.logger.info(
            "research_claim.deleted",
            board_id=str(board_id),
            claim_id=str(claim_id),
            origin=claim.origin.value,
            evidence_deleted=evidence_deleted,
            revision=revision,
        )
        return ResearchBoardRevisionRead(board_id=board_id, revision=revision)
