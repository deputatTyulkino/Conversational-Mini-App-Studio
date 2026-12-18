from app.domain.entities.inspect import InspectStatus
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class FailDataExplorer:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.logger = logger
        self.uow = uow

    async def __call__(self, ctx: LaunchContext, reason: str) -> None:
        async with self.uow as uow:
            inspect = await uow.inspect.get_for_update(ctx.inspect_id)
            if inspect is None or inspect.status != InspectStatus.STARTED:
                return
            inspect.fail({"message": reason})
            await uow.inspect.update(inspect)
            await uow.commit()
        self.logger.warning(
            f"Marked dataset as failed: inspect_id={ctx.inspect_id}, dataset_id={ctx.instance_id}"
        )
