from collections.abc import Sequence
from typing import Any

from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.uow.uow_interface import IUnitOfWork


class FailResearchBoard:
    """
    Ставит доске и записи в inspect-панели статус failed с причиной
    """

    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def __call__(
        self,
        ctx: LaunchContext,
        reason: str,
        details: Sequence[dict[str, Any]] = (),
    ) -> None:
        async with self.uow as uow:
            board = await uow.research_board.get_board(ctx.instance_id)
            if board is not None:
                board.mark_failed()
                await uow.research_board.update_board(board)

            inspect = await uow.inspect.get(ctx.inspect_id)
            if inspect is not None:
                inspect.fail({"message": reason, "details": list(details)})
                await uow.inspect.update(inspect)
            await uow.commit()
