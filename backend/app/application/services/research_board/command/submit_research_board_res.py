from datetime import timedelta
from uuid import UUID

from app.application.schemas.entities.research_board import ResearchBoardSummaryRead
from app.application.schemas.entities.research_board_commands import (
    SubmitResearchBoardResultRequest,
    SubmitResearchBoardResultResponse,
)
from app.application.services.research_board.common import (
    bump_board_revision,
    get_board_for_message,
)
from app.application.services.research_board.research_board_result import (
    build_result_payload,
    build_result_text,
)
from app.domain.common import utcnow
from app.domain.entities.audit import AuditAction, AuditDomain, AuditKind
from app.domain.entities.common import APP_IDS
from app.domain.entities.message import MessageDomain, MessageRole
from app.domain.entities.research_board.enums import BoardStatus
from app.domain.exceptions.inspect import InspectNotFoundError
from app.domain.exceptions.research_board import BoardNotFoundError, BoardNotReadyError
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger

RESULT_USER_MESSAGE_TEXT = "Вернуть в чат"


class SubmitResearchBoardResult:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.uow = uow
        self.logger = logger

    async def __call__(
        self,
        chat_id: UUID,
        message_id: UUID,
        board_id: UUID,
        data: SubmitResearchBoardResultRequest,
    ) -> SubmitResearchBoardResultResponse:
        async with self.uow as uow:
            board = await get_board_for_message(
                uow, self.logger, chat_id, message_id, board_id
            )
            board.ensure_editable(data.expected_revision)
            if board.status is not BoardStatus.READY:
                raise BoardNotReadyError(board_id=board_id, status=board.status.value)
            inspect = await uow.inspect.get_by_message(message_id)
            if inspect is None:
                raise InspectNotFoundError(message_id=str(message_id))
            revision = await bump_board_revision(uow, board, data.expected_revision)
            await uow.research_board.freeze_chat_boards(chat_id)
            snapshot = await uow.research_board.get_snapshot(board_id)
            if snapshot is None:
                raise BoardNotFoundError(board_id)
            summary = ResearchBoardSummaryRead.build(
                snapshot.sources, snapshot.claims, snapshot.evidence
            )
            payload = build_result_payload(snapshot, summary)
            now = utcnow()
            user_message = MessageDomain.create(
                chat_id=chat_id,
                role=MessageRole.USER,
                content=RESULT_USER_MESSAGE_TEXT,
                payload=None,
            )
            assistant_message = MessageDomain.create(
                chat_id=chat_id,
                role=MessageRole.ASSISTANT,
                content=build_result_text(summary),
                payload=payload.model_dump(mode="json"),
                created_at=now + timedelta(milliseconds=1),
            )
            await uow.message.add(user_message)
            await uow.message.add(assistant_message)
            await uow.chat.touch(chat_id)
            inspect.record_submission(
                {
                    "user_message_id": str(user_message.id),
                    "assistant_message_id": str(assistant_message.id),
                    "revision": revision,
                    "summary": summary.model_dump(mode="json"),
                }
            )
            await uow.inspect.update(inspect)
            await uow.audit.add(
                AuditDomain.build(
                    app_id=APP_IDS.RESEARCH_BOARD,
                    kind=AuditKind.CREATE,
                    action=AuditAction.RESULT_SUBMITTED,
                    actor="user",
                    requires_confirmation=False,
                    confirmed=False,
                    chat_id=chat_id,
                    inspect_id=inspect.id,
                    instance_id=board_id,
                    revision=revision,
                    details={
                        "user_message_id": str(user_message.id),
                        "assistant_message_id": str(assistant_message.id),
                        "summary": summary.model_dump(mode="json"),
                    },
                )
            )
            await uow.commit()
        self.logger.info(
            "research_board.result_submitted",
            board_id=str(board_id),
            assistant_message_id=str(assistant_message.id),
            claims_total=summary.claims_total,
            unreviewed=summary.evidence_unreviewed,
            revision=revision,
        )
        return SubmitResearchBoardResultResponse.build(
            data.user_client_message_id,
            data.assistant_client_message_id,
            user_message,
            assistant_message,
            snapshot,
        )
