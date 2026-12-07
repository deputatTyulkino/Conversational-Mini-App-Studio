from typing import Annotated

from app.application.services.research_board.command.run_research_board import (
    RunResearchBoard,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.infrastructure.dependencies.uow.uow_depends import get_uow
from fastapi import Depends


def get_run_research_board(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
) -> RunResearchBoard:
    return RunResearchBoard(uow)
