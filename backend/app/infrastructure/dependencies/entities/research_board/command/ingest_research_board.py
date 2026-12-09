from typing import Annotated

from app.application.services.research_board.command.ingest_research_board import (
    IngestResearchSources,
)
from app.domain.interfaces.storage.file_storage import IFileStorage
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.adapters.document_reader import DocumentReader
from app.infrastructure.adapters.splitter import RazdelFragmentSplitter
from app.infrastructure.adapters.text_embedder import RubertTinyEmbedder
from app.infrastructure.dependencies.storage.file_storage import (
    get_file_storage,
    get_tasks_file_storage,
)
from app.infrastructure.dependencies.uow.uow_depends import get_tasks_uow, get_uow
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends
from taskiq import TaskiqDepends


def get_ingest_research_board(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    file_storage: Annotated[IFileStorage, Depends(get_file_storage)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> IngestResearchSources:
    return IngestResearchSources(
        uow,
        DocumentReader(),
        RazdelFragmentSplitter(),
        RubertTinyEmbedder(),
        file_storage,
        logger,
    )


def get_tasks_ingest_research_board(
    uow: Annotated[IUnitOfWork, TaskiqDepends(get_tasks_uow)],
    file_storage: Annotated[IFileStorage, TaskiqDepends(get_tasks_file_storage)],
    logger: Annotated[ILogger, TaskiqDepends(get_logger)],
) -> IngestResearchSources:
    return IngestResearchSources(
        uow,
        DocumentReader(),
        RazdelFragmentSplitter(),
        RubertTinyEmbedder(),
        file_storage,
        logger,
    )
