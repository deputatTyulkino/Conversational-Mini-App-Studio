from typing import Annotated

from app.application.services.research_board.command.analyze_research_board import (
    AnalyzeResearchBoard,
)
from app.application.services.research_board.command.evidence_finder import (
    EvidenceFinder,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.adapters.claim_detector import ClaimDetector
from app.infrastructure.dependencies.entities.research_board.command.evidence_finder import (
    get_evidence_finder,
)
from app.infrastructure.dependencies.uow.uow_depends import get_tasks_uow, get_uow
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends
from taskiq import TaskiqDepends


def get_analyze_research_board(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    evidence_finder: Annotated[EvidenceFinder, Depends(get_evidence_finder)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> AnalyzeResearchBoard:
    return AnalyzeResearchBoard(
        uow,
        ClaimDetector(),
        evidence_finder,
        logger,
    )


def get_tasks_analyze_research_board(
    uow: Annotated[IUnitOfWork, TaskiqDepends(get_tasks_uow)],
    evidence_finder: Annotated[EvidenceFinder, Depends(get_evidence_finder)],
    logger: Annotated[ILogger, TaskiqDepends(get_logger)],
) -> AnalyzeResearchBoard:
    return AnalyzeResearchBoard(
        uow,
        ClaimDetector(),
        evidence_finder,
        logger,
    )
