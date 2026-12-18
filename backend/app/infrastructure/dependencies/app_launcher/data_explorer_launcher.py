from typing import Annotated

from app.application.services.data_explorer.command.data_explorer_launcher import (
    DataExplorerLauncher,
)
from app.application.services.data_explorer.command.fail_data_explorer import (
    FailDataExplorer,
)
from app.application.services.data_explorer.command.run_data_explorer import (
    RunDataExplorer,
)
from app.domain.interfaces.data_explorer.file_process import IDataExplorerFileProcess
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.adapters.data_explorer_file_process import (
    DataExplorerFileProcess,
)
from app.infrastructure.dependencies.uow.uow_depends import get_uow
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends


def get_data_explorer_queue() -> IDataExplorerFileProcess:
    return DataExplorerFileProcess()


def get_data_explorer_launcher(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    queue: Annotated[IDataExplorerFileProcess, Depends(get_data_explorer_queue)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> DataExplorerLauncher:
    return DataExplorerLauncher(
        RunDataExplorer(uow, logger), queue, FailDataExplorer(uow, logger), logger
    )
