from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.data_explorer.file_process import IDataExplorerFileProcess
from app.infrastructure.taskiq.broker import broker
from pydantic import TypeAdapter
from taskiq.kicker import AsyncKicker

CSV_TASK_NAME = "data_explorer.file_process"
_launch_context = TypeAdapter(LaunchContext)


class DataExplorerFileProcess(IDataExplorerFileProcess):
    async def execute(self, ctx: LaunchContext) -> None:
        await AsyncKicker(CSV_TASK_NAME, broker, {}).kiq(
            _launch_context.dump_python(ctx, mode="json")
        )
