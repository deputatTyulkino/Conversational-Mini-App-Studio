from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.data_explorer.dataset import DatasetDomain
from app.domain.entities.data_explorer.table import Column, ColumnType, Table
from app.domain.interfaces.entities.data_explorer import IDataExplorerRepo
from app.domain.logging.i_logger import ILogger
from app.infrastructure.db.models.data_explorer import DatasetORM


class DataExplorerRepo(IDataExplorerRepo):
    def __init__(self, session: AsyncSession, logger: ILogger):
        self.session = session
        self.logger = logger

    @staticmethod
    def _to_orm_model(dataset: DatasetDomain) -> DatasetORM:
        return DatasetORM(
            id=dataset.id,
            chat_id=dataset.chat_id,
            message_id=dataset.message_id,
            attachment_id=dataset.attachment_id,
            columns=[
                {"name": col.name, "kind": col.kind.value}
                for col in dataset.table.columns
            ],
            rows=[list(row) for row in dataset.table.rows],
        )

    @staticmethod
    def _to_domain_model(record: DatasetORM) -> DatasetDomain:
        table = Table(
            tuple(
                Column(col["name"], ColumnType(col["kind"])) for col in record.columns
            ),
            tuple(tuple(row) for row in record.rows),
        )
        return DatasetDomain(
            record.id, record.chat_id, record.message_id, record.attachment_id, table
        )

    async def add_dataset(self, dataset: DatasetDomain) -> None:
        self.session.add(self._to_orm_model(dataset))
        await self.session.flush()
        self.logger.debug(f"Inserted dataset snapshot: dataset_id={dataset.id}")

    async def get_dataset(self, dataset_id: UUID) -> DatasetDomain | None:
        record = await self.session.get(DatasetORM, dataset_id)
        if record is None:
            return None
        return self._to_domain_model(record)
