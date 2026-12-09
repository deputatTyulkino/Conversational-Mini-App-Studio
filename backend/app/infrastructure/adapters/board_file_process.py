from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.board_file_process.board_file_process_interface import (
    IBoardFileProcess,
)
from app.infrastructure.taskiq.broker import broker
from taskiq import AsyncBroker
from taskiq.kicker import AsyncKicker


class BoardFileProcess(IBoardFileProcess):
    async def execute(self, ctx: LaunchContext) -> None:
        if not isinstance(broker, AsyncBroker):
            raise TypeError("Broker не того типа, должен быть AsyncBroker")
        await AsyncKicker("research_board.file_process", broker, {}).kiq(ctx)
