import logging
from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from app.domain.interfaces.audit.audit_interface import IAuditRepo
from app.domain.interfaces.entities.attachment import IAttachmentRepo
from app.domain.interfaces.entities.chat import IChatRepo
from app.domain.interfaces.entities.data_explorer import IDataExplorerRepo
from app.domain.interfaces.entities.message import IMessageRepo
from app.domain.interfaces.entities.project import IProjectRepo
from app.domain.interfaces.entities.project_planner import IProjectPlannerRepo
from app.domain.interfaces.entities.research_board.board import IResearchBoardRepo
from app.domain.interfaces.entities.research_board.fragment import IResearchFragmentRepo
from app.domain.interfaces.inspect.inspect_interface import IInspectRepo

logger = logging.getLogger(__name__)


class IUnitOfWork(ABC):
    @property
    @abstractmethod
    def project_planner(self) -> IProjectPlannerRepo: ...

    @property
    @abstractmethod
    def data_explorer(self) -> IDataExplorerRepo: ...

    @property
    @abstractmethod
    def chat(sellf) -> IChatRepo: ...

    @property
    @abstractmethod
    def message(self) -> IMessageRepo: ...

    @property
    @abstractmethod
    def project(self) -> IProjectRepo: ...

    @property
    @abstractmethod
    def attachment(self) -> IAttachmentRepo: ...

    @property
    @abstractmethod
    def research_board(self) -> IResearchBoardRepo: ...

    @property
    @abstractmethod
    def fragment(self) -> IResearchFragmentRepo: ...

    @property
    @abstractmethod
    def inspect(self) -> IInspectRepo: ...

    @property
    @abstractmethod
    def audit(self) -> IAuditRepo: ...

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...

    @abstractmethod
    async def flush(self) -> None: ...
