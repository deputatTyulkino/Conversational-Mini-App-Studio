from typing import Annotated

from app.application.services.research_board.command.fail_research_board import (
    FailResearchBoard,
)
from app.application.services.research_board.command.research_board_launcher import (
    ResearchBoardLauncher,
)
from app.application.services.research_board.command.run_research_board import (
    RunResearchBoard,
)
from app.domain.interfaces.board_file_process.board_file_process_interface import (
    IBoardFileProcess,
)
from app.domain.logging.i_logger import ILogger
from app.infrastructure.dependencies.app_launcher.board_file_process import (
    get_board_file_process,
)
from app.infrastructure.dependencies.entities.research_board.command.fail_research_board import (
    get_fail_research_board,
)
from app.infrastructure.dependencies.entities.research_board.command.run_research_board import (
    get_run_research_board,
)
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends


def get_research_board_launcher(
    run_research_board: Annotated[RunResearchBoard, Depends(get_run_research_board)],
    board_file_process: Annotated[IBoardFileProcess, Depends(get_board_file_process)],
    fail_board: Annotated[FailResearchBoard, Depends(get_fail_research_board)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> ResearchBoardLauncher:
    return ResearchBoardLauncher(
        run_research_board, board_file_process, fail_board, logger
    )
