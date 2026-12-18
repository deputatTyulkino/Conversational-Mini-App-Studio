from typing import Annotated

from app.application.services.data_explorer.command.process_data_explorer import (
    ProcessDataExplorer,
)
from app.application.services.research_board.command.process_research_board import (
    ProcessResearchBoard,
)
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.infrastructure.adapters.data_explorer_file_process import CSV_TASK_NAME
from app.infrastructure.dependencies.entities.data_explorer import (
    get_tasks_process_data_explorer,
)
from app.infrastructure.dependencies.entities.research_board.command.process_research_board import (
    get_tasks_process_research_board,
)
from app.infrastructure.taskiq.broker import broker
from taskiq import TaskiqDepends


@broker.task(
    task_name="research_board.file_process", retry_on_error=True, max_retries=3
)
async def board_file_process(
    ctx: LaunchContext,
    board_process_file: Annotated[
        ProcessResearchBoard, TaskiqDepends(get_tasks_process_research_board)
    ],
) -> None:
    await board_process_file(ctx)


@broker.task(task_name=CSV_TASK_NAME, retry_on_error=True, max_retries=3)
async def data_explorer_file_process(
    ctx: LaunchContext,
    process: Annotated[
        ProcessDataExplorer, TaskiqDepends(get_tasks_process_data_explorer)
    ],
) -> None:
    await process(ctx)
