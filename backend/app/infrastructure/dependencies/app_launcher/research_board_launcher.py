from app.application.services.research_board.command.research_board_launcher import (
    ResearchBoardLauncher,
)


def get_research_board_launcher() -> ResearchBoardLauncher:
    return ResearchBoardLauncher()
