from app.application.services.research_board.command.fail_research_board import (
    FailResearchBoard,
)
from app.application.services.research_board.command.run_research_board import (
    RunResearchBoard,
)
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.app_launcher.app_launcher_interface import IAppLauncher
from app.domain.interfaces.board_file_process.board_file_process_interface import (
    IBoardFileProcess,
)
from app.domain.logging.i_logger import ILogger


class ResearchBoardLauncher(IAppLauncher):
    app_id = "research_board"
    manifest_version = "1.0.0"

    def __init__(
        self,
        run_research_board: RunResearchBoard,
        board_file_process: IBoardFileProcess,
        fail_board: FailResearchBoard,
        logger: ILogger,
    ):
        self.run_research_board = run_research_board
        self.board_file_process = board_file_process
        self.fail_board = fail_board
        self.logger = logger

    async def prepare(self, ctx: LaunchContext) -> None:
        await self.run_research_board(ctx)

    async def start(self, ctx: LaunchContext) -> None:
        try:
            await self.board_file_process.execute(ctx)
        except Exception:
            self.logger.exception(
                "research_board_enqueue_failed",
                inspect_id=str(ctx.inspect_id),
                board_id=str(ctx.instance_id),
            )
            await self.fail_board(ctx, "Не удалось поставить обработку в очередь")
