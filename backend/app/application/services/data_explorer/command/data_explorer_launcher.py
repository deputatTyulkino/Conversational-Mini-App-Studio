from app.application.services.data_explorer.command.fail_data_explorer import (
    FailDataExplorer,
)
from app.application.services.data_explorer.command.run_data_explorer import (
    RunDataExplorer,
)
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.app_launcher.app_launcher_interface import IAppLauncher
from app.domain.interfaces.data_explorer.file_process import IDataExplorerFileProcess
from app.domain.logging.i_logger import ILogger


class DataExplorerLauncher(IAppLauncher):
    app_id = "data_explorer"
    manifest_version = "1.0.0"

    def __init__(
        self,
        run: RunDataExplorer,
        queue: IDataExplorerFileProcess,
        fail: FailDataExplorer,
        logger: ILogger,
    ):
        self.run = run
        self.queue = queue
        self.fail = fail
        self.logger = logger

    async def prepare(self, ctx: LaunchContext) -> None:
        await self.run(ctx)

    async def start(self, ctx: LaunchContext) -> None:
        try:
            await self.queue.execute(ctx)
        except Exception:
            self.logger.exception(
                f"Failed to enqueue CSV processing: inspect_id={ctx.inspect_id}, dataset_id={ctx.instance_id}"
            )
            await self.fail(ctx, "Не удалось поставить обработку CSV в очередь")
        else:
            self.logger.info(
                f"Enqueued CSV processing: inspect_id={ctx.inspect_id}, dataset_id={ctx.instance_id}"
            )
