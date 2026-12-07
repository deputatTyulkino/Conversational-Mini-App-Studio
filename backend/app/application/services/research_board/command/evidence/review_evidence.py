from uuid import UUID

from app.application.schemas.entities.research_board import (
    ResearchEvidenceMutationRead,
    ReviewRequest,
)
from app.application.services.research_board.common import (
    bump_board_revision,
    get_board_for_message,
)
from app.domain.entities.audit import AuditAction, AuditDomain, AuditKind
from app.domain.entities.common import APP_IDS
from app.domain.entities.research_board.enums import ReviewStatus
from app.domain.exceptions.research_board import EvidenceNotFoundError
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class ReviewEvidence:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.uow = uow
        self.logger = logger

    async def __call__(
        self,
        chat_id: UUID,
        message_id: UUID,
        board_id: UUID,
        evidence_id: UUID,
        data: ReviewRequest,
    ) -> ResearchEvidenceMutationRead:
        async with self.uow as uow:
            board = await get_board_for_message(
                uow, self.logger, chat_id, message_id, board_id
            )
            board.ensure_editable(data.expected_revision)
            evidence = await uow.research_board.get_evidence(board_id, evidence_id)
            if evidence is None:
                raise EvidenceNotFoundError(evidence_id)
            changed = evidence.status is not data.status
            if changed:
                previous_status = evidence.status
                revision = await bump_board_revision(uow, board, data.expected_revision)
                if data.status is ReviewStatus.ACCEPTED:
                    evidence.accept()
                    action = AuditAction.EVIDENCE_ACCEPTED
                else:
                    evidence.reject()
                    action = AuditAction.EVIDENCE_REJECTED
                await uow.research_board.update_evidence(evidence)
                await uow.audit.add(
                    AuditDomain.build(
                        app_id=APP_IDS.RESEARCH_BOARD,
                        kind=AuditKind.REVIEW,
                        action=action,
                        actor="user",
                        requires_confirmation=False,
                        confirmed=False,
                        chat_id=chat_id,
                        instance_id=board_id,
                        revision=revision,
                        details={
                            "evidence_id": str(evidence.id),
                            "claim_id": str(evidence.claim_id),
                            "fragment_id": str(evidence.fragment_id),
                            "relation": evidence.relation.value,
                            "origin": evidence.origin.value,
                            "produced_by": evidence.produced_by,
                            "previous_status": previous_status.value,
                            "status": evidence.status.value,
                        },
                    )
                )
                await uow.commit()
            else:
                revision = board.revision
        self.logger.info(
            "research_evidence.reviewed",
            board_id=str(board_id),
            evidence_id=str(evidence_id),
            relation=evidence.relation.value,
            status=evidence.status.value,
            changed=changed,
            revision=revision,
        )
        return ResearchEvidenceMutationRead.build(revision, evidence)
