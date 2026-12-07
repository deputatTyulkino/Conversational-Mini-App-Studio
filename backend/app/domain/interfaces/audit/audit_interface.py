from abc import ABC, abstractmethod
from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.audit import AuditDomain, AuditKind


class IAuditRepo(ABC):
    @abstractmethod
    async def add(self, audit: AuditDomain) -> None: ...

    @abstractmethod
    async def list_by_instance(
        self,
        instance_id: UUID,
        limit: int,
        offset: int = 0,
        kinds: Sequence[AuditKind] | None = None,
    ) -> list[AuditDomain]: ...

    @abstractmethod
    async def list_by_chat(
        self, chat_id: UUID, limit: int, offset: int = 0
    ) -> list[AuditDomain]: ...
