from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.data_explorer.dataset import DatasetDomain


class IDataExplorerRepo(ABC):
    @abstractmethod
    async def add_dataset(self, dataset: DatasetDomain) -> None: ...

    @abstractmethod
    async def get_dataset(self, dataset_id: UUID) -> DatasetDomain | None: ...
