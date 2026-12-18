from app.domain.entities.inspect import InspectDomain, InspectStatus
from app.domain.exceptions.analysis import InvalidAppParamsError
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class RunDataExplorer:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.logger = logger
        self.uow = uow

    async def __call__(self, ctx: LaunchContext) -> None:
        inspect = InspectDomain.start_process(
            id=ctx.inspect_id,
            chat_id=ctx.chat_id,
            message_id=ctx.assistant_message_id,
            status=InspectStatus.STARTED,
            route_method=ctx.route_method,
            route_confidence=ctx.route_confidence,
            app_id=ctx.app_id,
            instance_id=ctx.instance_id,
        )
        inspect.params = {"attachment_ids": [str(item) for item in ctx.attachment_ids]}
        reason = None
        if len(ctx.attachment_ids) != 1:
            reason = "Выберите один CSV-файл"
        else:
            attachment = await self.uow.attachment.get(ctx.attachment_ids[0])
            if (
                attachment is None
                or attachment.chat_id not in (None, ctx.chat_id)
                or attachment.message_id != ctx.user_message_id
            ):
                reason = "Вложение недоступно для этого сообщения"
            elif attachment.extension.lower().lstrip(".") != "csv":
                reason = "Поддерживается только CSV"
        errors = [{"field": "attachment_ids", "message": reason}] if reason else []
        inspect.record_validation(errors)
        if reason:
            inspect.fail({"message": reason})
        await self.uow.inspect.start(inspect)
        if errors:
            self.logger.warning(
                f"Rejected CSV launch: inspect_id={ctx.inspect_id}, reason={reason}"
            )
            raise InvalidAppParamsError(errors)
        self.logger.info(
            f"Prepared CSV launch: inspect_id={ctx.inspect_id}, dataset_id={ctx.instance_id}, attachment_id={ctx.attachment_ids[0]}"
        )
