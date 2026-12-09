from app.domain.interfaces.board_file_process.board_file_process_interface import (
    IBoardFileProcess,
)
from app.infrastructure.adapters.board_file_process import BoardFileProcess


def get_board_file_process() -> IBoardFileProcess:
    return BoardFileProcess()
