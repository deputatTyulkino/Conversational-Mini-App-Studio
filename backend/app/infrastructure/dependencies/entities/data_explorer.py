from typing import Annotated

from fastapi import Depends
from taskiq import TaskiqDepends

from app.application.services.data_explorer.command.fail_data_explorer import (
    FailDataExplorer,
)
from app.application.services.data_explorer.command.process_data_explorer import (
    ProcessDataExplorer,
)
from app.application.services.data_explorer.command.submit_result import (
    SubmitDatasetResult,
)
from app.application.services.data_explorer.queries.get_data_explorer import (
    GetDataExplorer,
)
from app.domain.interfaces.data_explorer.csv_reader import ICsvReader
from app.domain.interfaces.storage.file_storage import IFileStorage
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.adapters.csv_reader import CsvReader
from app.infrastructure.dependencies.storage.file_storage import get_tasks_file_storage
from app.infrastructure.dependencies.uow.uow_depends import get_tasks_uow, get_uow
from app.infrastructure.logging.logger import get_logger


def get_csv_reader() -> ICsvReader:
    return CsvReader()


def get_tasks_process_data_explorer(
    uow: Annotated[IUnitOfWork, TaskiqDepends(get_tasks_uow)],
    storage: Annotated[IFileStorage, TaskiqDepends(get_tasks_file_storage)],
    reader: Annotated[ICsvReader, TaskiqDepends(get_csv_reader)],
    logger: Annotated[ILogger, TaskiqDepends(get_logger)],
) -> ProcessDataExplorer:
    return ProcessDataExplorer(
        uow, storage, reader, FailDataExplorer(uow, logger), logger
    )


def get_data_explorer_query(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> GetDataExplorer:
    return GetDataExplorer(uow, logger)


def get_submit_dataset_result(
    query: Annotated[GetDataExplorer, Depends(get_data_explorer_query)],
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
) -> SubmitDatasetResult:
    return SubmitDatasetResult(query, uow)
