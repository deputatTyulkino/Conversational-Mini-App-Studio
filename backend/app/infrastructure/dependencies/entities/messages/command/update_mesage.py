from typing import Annotated

from app.application.services.messages.command.update_message import (
    UpdateMessageService,
)
from app.domain.interfaces.app_launcher.app_launcher_interface import IAppLauncher
from app.domain.interfaces.storage.file_storage import IFileStorage
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.dependencies.app_launcher.data_explorer_launcher import (
    get_data_explorer_launcher,
)
from app.infrastructure.dependencies.app_launcher.research_board_launcher import (
    get_research_board_launcher,
)
from app.infrastructure.dependencies.entities.project_planner import (
    get_project_planner_launcher,
)
from app.infrastructure.dependencies.storage.file_storage import get_file_storage
from app.infrastructure.dependencies.uow.uow_depends import get_uow
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends, Request


def update_message_service(
    request: Request,
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
    file_storage: Annotated[IFileStorage, Depends(get_file_storage)],
    app_launcher: Annotated[IAppLauncher, Depends(get_research_board_launcher)],
    data_explorer: Annotated[IAppLauncher, Depends(get_data_explorer_launcher)],
    planner: Annotated[IAppLauncher, Depends(get_project_planner_launcher)],
) -> UpdateMessageService:
    return UpdateMessageService(
        uow,
        logger,
        request.app.state.tool_router,
        file_storage,
        app_launcher,
        data_explorer,
        planner,
    )
