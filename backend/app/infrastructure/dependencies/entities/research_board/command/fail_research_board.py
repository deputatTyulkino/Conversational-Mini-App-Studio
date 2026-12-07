from typing import Annotated

from app.application.services.research_board.command.fail_research_board import (
    FailResearchBoard,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.infrastructure.dependencies.uow.uow_depends import get_tasks_uow, get_uow
from fastapi import Depends
from taskiq import TaskiqDepends


def get_fail_refsearch_board(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
) -> FailResearchBoard:
    return FailResearchBoard(uow)


def get_tasks_fail_refsearch_board(
    uow: Annotated[IUnitOfWork, TaskiqDepends(get_tasks_uow)],
) -> FailResearchBoard:
    return FailResearchBoard(uow)
