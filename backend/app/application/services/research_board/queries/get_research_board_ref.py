from uuid import UUID

from app.application.schemas.entities.research_board import ResearchBoardRefRead
from app.application.services.research_board.common import get_board_for_message
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class GetResearchBoardRef:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.uow = uow
        self.logger = logger

    async def __call__(
        self, chat_id: UUID, message_id: UUID, board_id: UUID
    ) -> ResearchBoardRefRead:
        self.logger.debug(
            f"Get board ref: chat_id={chat_id}, message_id={message_id}, "
            f"board_id={board_id}"
        )
        async with self.uow as uow:
            board = await get_board_for_message(
                uow, self.logger, chat_id, message_id, board_id
            )
            self.logger.debug(
                f"Board ref returned: board_id={board_id}, status={board.status}"
            )
        return ResearchBoardRefRead(
            board_id=board.id,
            revision=board.revision,
            status=board.status,
            is_frozen=board.is_frozen,
        )
