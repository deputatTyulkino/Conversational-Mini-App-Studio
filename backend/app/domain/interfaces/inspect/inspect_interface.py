from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.inspect import InspectDomain


class IInspectRepo(ABC):
    @abstractmethod
    async def start(self, inspect: InspectDomain) -> None: ...

    @abstractmethod
    async def get(self, inspect_id: UUID) -> InspectDomain | None: ...

    @abstractmethod
    async def get_by_message(self, message_id: UUID) -> InspectDomain | None: ...

    @abstractmethod
    async def update(self, inspect: InspectDomain) -> None: ...
