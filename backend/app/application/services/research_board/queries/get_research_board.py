from uuid import UUID

from app.application.schemas.entities.research_board import ResearchBoardRead
from app.application.services.research_board.common import get_board_for_message
from app.domain.entities.research_board.enums import BoardStatus
from app.domain.exceptions.research_board import (
    BoardNotFoundError,
    BoardNotReadyError,
    ResearchBoardProcessingError,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class GetResearchBoard:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.uow = uow
        self.logger = logger

    async def __call__(
        self, chat_id: UUID, message_id: UUID, board_id: UUID
    ) -> ResearchBoardRead:
        self.logger.debug(
            f"Get board: chat_id={chat_id}, message_id={message_id}, board_id={board_id}"
        )
        async with self.uow as uow:
            board = await get_board_for_message(
                uow, self.logger, chat_id, message_id, board_id
            )
            if board.status == BoardStatus.ANALYZING:
                self.logger.info(
                    f"Get board failed, board not ready: board_id={board_id}, "
                    f"status={board.status}"
                )
                raise BoardNotReadyError(board_id, board.status)
            if board.status == BoardStatus.FAILED:
                self.logger.info(
                    f"Analyze process board failed: board_id={board_id}, "
                    f"status={board.status}"
                )
                raise ResearchBoardProcessingError()
            board_snapshot = await uow.research_board.get_snapshot(board_id)
            if board_snapshot is None:
                self.logger.warning(
                    f"Get board failed, snapshot disappeared after board lookup: "
                    f"board_id={board_id}"
                )
                raise BoardNotFoundError(board_id)
        self.logger.debug(
            f"Board returned: board_id={board_id}, status={board_snapshot.board.status}, "
            f"revision={board_snapshot.board.revision}"
        )
        return ResearchBoardRead.build(board_snapshot)
