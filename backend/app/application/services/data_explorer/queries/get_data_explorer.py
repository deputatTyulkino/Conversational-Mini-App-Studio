from uuid import UUID

from app.application.schemas.entities.data_explorer import (
    DataExplorerRead,
    DataExplorerViewRequest,
)
from app.domain.entities.data_explorer.table import ColumnType
from app.domain.entities.inspect import InspectStatus
from app.domain.exceptions.inspect import InspectNotFoundError, InspectStateError
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class GetDataExplorer:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.logger = logger
        self.uow = uow

    async def __call__(
        self,
        chat_id: UUID,
        instance_id: UUID,
        settings: DataExplorerViewRequest | None = None,
        *,
        message_id: UUID | None = None,
    ) -> DataExplorerRead:
        async with self.uow as uow:
            runs = await uow.inspect.list_by_instance_ids([instance_id])
            run = runs.get(instance_id)
            if (
                run is None
                or run.chat_id != chat_id
                or run.app_id != "data_explorer"
                or (message_id is not None and run.message_id != message_id)
            ):
                raise InspectNotFoundError()
            if run.status != InspectStatus.COMPLETED:
                error = (run.result or {}).get("error", {}).get("message")
                self.logger.debug(
                    f"Read dataset status: inspect_id={run.id}, status={run.status.value}"
                )
                return DataExplorerRead(status=run.status, error=error)
            dataset = await uow.data_explorer.get_dataset(instance_id)
            if dataset is None:
                raise InspectStateError("Отсутствует результат обработки CSV")
        table = dataset.table
        view = (settings or DataExplorerViewRequest()).to_settings().apply(table)
        self.logger.debug(
            f"Built dataset view: inspect_id={run.id}, dataset_id={instance_id}, rows={len(view.rows)}"
        )
        return DataExplorerRead(
            status=run.status,
            columns=table.columns,
            view=view,
            text_options={
                col.name: table.text_options(col.name)
                for col in table.columns
                if col.kind == ColumnType.TEXT
            },
            number_bounds={
                col.name: table.number_bounds(col.name)
                for col in table.columns
                if col.kind == ColumnType.NUMBER
            },
        )
