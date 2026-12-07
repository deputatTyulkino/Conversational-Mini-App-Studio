from typing import Annotated

from app.application.services.research_board.command.submit_research_board_res import (
    SubmitResearchBoardResult,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.dependencies.uow.uow_depends import get_uow
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends


def get_submit_research_board(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> SubmitResearchBoardResult:
    return SubmitResearchBoardResult(uow, logger)
