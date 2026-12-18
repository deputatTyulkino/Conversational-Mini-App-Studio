from asyncio import to_thread

from app.application.schemas.entities.data_explorer import DataExplorerProcessingResult
from app.application.services.data_explorer.command.fail_data_explorer import (
    FailDataExplorer,
)
from app.domain.entities.data_explorer.dataset import DatasetDomain
from app.domain.entities.inspect import InspectStatus
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.data_explorer.csv_reader import ICsvReader
from app.domain.interfaces.storage.file_storage import IFileStorage
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class ProcessDataExplorer:
    def __init__(
        self,
        uow: IUnitOfWork,
        storage: IFileStorage,
        reader: ICsvReader,
        fail: FailDataExplorer,
        logger: ILogger,
    ):
        self.uow = uow
        self.storage = storage
        self.reader = reader
        self.fail = fail
        self.logger = logger

    async def __call__(self, ctx: LaunchContext) -> None:
        try:
            await self._process(ctx)
        except Exception:
            self.logger.warning(f"Failed to process CSV: inspect_id={ctx.inspect_id}")
            await self.fail(ctx, "Не удалось завершить обработку CSV")
            raise

    async def _process(self, ctx: LaunchContext) -> None:
        async with self.uow as uow:
            inspect = await uow.inspect.get(ctx.inspect_id)
            if inspect is None or inspect.status != InspectStatus.STARTED:
                return
            (attachment_id,) = ctx.attachment_ids
            attachment = await uow.attachment.get(attachment_id)
        if (
            attachment is None
            or attachment.chat_id not in (None, ctx.chat_id)
            or attachment.message_id != ctx.user_message_id
        ):
            await self.fail(ctx, "Вложение недоступно")
            return
        try:
            self.logger.info(
                f"Started CSV processing: inspect_id={ctx.inspect_id}, attachment_id={attachment_id}"
            )
            stream = await self.storage.open_stream(attachment.relative_path)
            content = bytearray()
            async for chunk in stream:
                content.extend(chunk)
            table = await to_thread(self.reader.read, bytes(content))
        except (OSError, ValueError):
            self.logger.warning(
                f"Failed to read CSV: inspect_id={ctx.inspect_id}, attachment_id={attachment_id}"
            )
            await self.fail(ctx, "Не удалось прочитать CSV")
            return
        async with self.uow as uow:
            inspect = await uow.inspect.get_for_update(ctx.inspect_id)
            if inspect is None or inspect.status != InspectStatus.STARTED:
                return
            dataset = DatasetDomain(
                ctx.instance_id,
                ctx.chat_id,
                ctx.assistant_message_id,
                attachment_id,
                table,
            )
            await uow.data_explorer.add_dataset(dataset)
            result = DataExplorerProcessingResult(
                dataset_id=dataset.id, rows=len(table.rows), columns=len(table.columns)
            )
            inspect.complete(result.model_dump(mode="json"))
            await uow.inspect.update(inspect)
            await uow.commit()
        self.logger.info(
            f"Saved dataset: inspect_id={ctx.inspect_id}, dataset_id={dataset.id}, rows={result.rows}, columns={result.columns}"
        )
