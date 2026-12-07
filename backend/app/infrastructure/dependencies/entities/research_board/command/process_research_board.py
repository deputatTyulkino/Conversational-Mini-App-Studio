from typing import Annotated

from app.application.services.research_board.command.analyze_research_board import (
    AnalyzeResearchBoard,
)
from app.application.services.research_board.command.fail_research_board import (
    FailResearchBoard,
)
from app.application.services.research_board.command.ingest_research_board import (
    IngestResearchSources,
)
from app.application.services.research_board.command.process_research_board import (
    ProcessResearchBoard,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.dependencies.entities.research_board.command.analyze_research_board import (
    get_analyze_research_board,
    get_tasks_analyze_research_board,
)
from app.infrastructure.dependencies.entities.research_board.command.fail_research_board import (
    get_fail_refsearch_board,
    get_tasks_fail_refsearch_board,
)
from app.infrastructure.dependencies.entities.research_board.command.ingest_research_board import (
    get_ingest_research_board,
    get_tasks_ingest_research_board,
)
from app.infrastructure.dependencies.uow.uow_depends import get_tasks_uow, get_uow
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends
from taskiq import TaskiqDepends


def get_process_research_board(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    ingest_sources: Annotated[
        IngestResearchSources, Depends(get_ingest_research_board)
    ],
    analyze_board: Annotated[AnalyzeResearchBoard, Depends(get_analyze_research_board)],
    fail_board: Annotated[FailResearchBoard, Depends(get_fail_refsearch_board)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> ProcessResearchBoard:
    return ProcessResearchBoard(uow, ingest_sources, analyze_board, fail_board, logger)


def get_tasks_process_research_board(
    uow: Annotated[IUnitOfWork, TaskiqDepends(get_tasks_uow)],
    ingest_sources: Annotated[
        IngestResearchSources, TaskiqDepends(get_tasks_ingest_research_board)
    ],
    analyze_board: Annotated[
        AnalyzeResearchBoard, TaskiqDepends(get_tasks_analyze_research_board)
    ],
    fail_board: Annotated[
        FailResearchBoard, TaskiqDepends(get_tasks_fail_refsearch_board)
    ],
    logger: Annotated[ILogger, TaskiqDepends(get_logger)],
) -> ProcessResearchBoard:
    return ProcessResearchBoard(uow, ingest_sources, analyze_board, fail_board, logger)
