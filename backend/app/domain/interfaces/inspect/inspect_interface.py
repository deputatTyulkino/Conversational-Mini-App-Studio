from abc import ABC, abstractmethod
from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.inspect import InspectDomain


class IInspectRepo(ABC):
    @abstractmethod
    async def start(self, inspect: InspectDomain) -> None: ...

    @abstractmethod
    async def get(self, inspect_id: UUID) -> InspectDomain | None: ...

    @abstractmethod
    async def get_for_update(self, inspect_id: UUID) -> InspectDomain | None: ...

    @abstractmethod
    async def get_by_message(self, message_id: UUID) -> InspectDomain | None: ...

    @abstractmethod
    async def update(self, inspect: InspectDomain) -> None: ...

    @abstractmethod
    async def list_by_instance_ids(
        self, instance_ids: Sequence[UUID]
    ) -> dict[UUID | None, InspectDomain]: ...

    @abstractmethod
    async def list_by_message_ids(
        self, message_ids: Sequence[UUID]
    ) -> dict[UUID, InspectDomain]: ...
