from uuid import UUID

from app.domain.entities.research_board.board import BoardDomain
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.exceptions.chat import ChatNotFoundError
from app.domain.exceptions.message import MessageNotFoundError
from app.domain.exceptions.research_board import (
    BoardNotFoundError,
    FragmentNotFoundError,
    FragmentNotInBoardError,
    RevisionConflictError,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


async def get_board_for_message(
    uow: IUnitOfWork,
    logger: ILogger,
    chat_id: UUID,
    message_id: UUID,
    board_id: UUID,
) -> BoardDomain:
    exists_chat = await uow.chat.exists(chat_id)
    if not exists_chat:
        logger.info(f"Get board failed, chat not found: chat_id={chat_id}")
        raise ChatNotFoundError(chat_id)
    exists_message = await uow.message.exists(message_id)
    if not exists_message:
        logger.info(f"Get board failed, message not found: message_id={message_id}")
        raise MessageNotFoundError(message_id)
    board = await uow.research_board.get_board(board_id)
    if board is None:
        logger.info(f"Get board failed, board not found: board_id={board_id}")
        raise BoardNotFoundError(board_id)
    if board.chat_id != chat_id or board.message_id != message_id:
        logger.warning(
            f"Get board failed, ownership mismatch: board_id={board_id}, "
            f"requested_chat_id={chat_id}, requested_message_id={message_id}"
        )
        raise BoardNotFoundError(board_id)
    return board


async def get_board_fragment(
    uow: IUnitOfWork, board: BoardDomain, fragment_id: UUID
) -> FragmentDomain:
    fragments = await uow.fragment.get_many([fragment_id])
    if not fragments:
        raise FragmentNotFoundError(fragment_id)
    fragment = fragments[0]
    sources = await uow.research_board.list_sources(board.id)
    if fragment.source_id not in {source.id for source in sources}:
        raise FragmentNotInBoardError(fragment.id, board.id)
    return fragment


async def bump_board_revision(
    uow: IUnitOfWork, board: BoardDomain, expected_revision: int
) -> int:
    revision = await uow.research_board.bump_revision(board.id, expected_revision)
    if revision is None:
        current = await uow.research_board.get_board(board.id)
        actual = current.revision if current is not None else expected_revision
        raise RevisionConflictError(board.id, expected_revision, actual)
    return revision
