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
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.repositories.audit.audit_repo import AuditRepo
from app.infrastructure.repositories.entities.attachment import AttachmentRepo
from app.infrastructure.repositories.entities.chat import ChatRepo
from app.infrastructure.repositories.entities.data_explorer import DataExplorerRepo
from app.infrastructure.repositories.entities.message import MessageRepo
from app.infrastructure.repositories.entities.project import ProjectRepo
from app.infrastructure.repositories.entities.project_planner import ProjectPlannerRepo
from app.infrastructure.repositories.entities.research_board.board import (
    ResearchBoardRepo,
)
from app.infrastructure.repositories.entities.research_board.fragment import (
    ResearchFragmentRepo,
)
from app.infrastructure.repositories.inspect.inspect_repo import InspectRepo
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


class UnitOfWork(IUnitOfWork):
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        logger: ILogger,
    ):
        self._data_explorer: IDataExplorerRepo | None = None
        self._project_planner: IProjectPlannerRepo | None = None
        self.logger = logger
        self.session_factory = session_factory
        self.session: AsyncSession | None = None
        self._message: IMessageRepo | None = None
        self._chat: IChatRepo | None = None
        self._project: IProjectRepo | None = None
        self._attachment: IAttachmentRepo | None = None
        self._research_board: IResearchBoardRepo | None = None
        self._research_board_fragment: IResearchFragmentRepo | None = None
        self._inspect: IInspectRepo | None = None
        self._audit: IAuditRepo | None = None

    @property
    def data_explorer(self) -> IDataExplorerRepo:
        if self._data_explorer is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._data_explorer

    @property
    def project_planner(self) -> IProjectPlannerRepo:
        if self._project_planner is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._project_planner

    @property
    def message(self) -> IMessageRepo:
        if self._message is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._message

    @property
    def chat(self) -> IChatRepo:
        if self._chat is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._chat

    @property
    def project(self) -> IProjectRepo:
        if self._project is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._project

    @property
    def attachment(self) -> IAttachmentRepo:
        if self._attachment is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._attachment

    @property
    def research_board(self) -> IResearchBoardRepo:
        if self._research_board is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._research_board

    @property
    def fragment(self) -> IResearchFragmentRepo:
        if self._research_board_fragment is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._research_board_fragment

    @property
    def inspect(self) -> IInspectRepo:
        if self._inspect is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._inspect

    @property
    def audit(self) -> IAuditRepo:
        if self._audit is None:
            raise RuntimeError("Unit of Work не инициализирован")
        return self._audit

    async def __aenter__(self) -> Self:
        if self.session is not None:
            raise RuntimeError("UnitOfWork уже активен")
        self.session = self.session_factory()
        self._data_explorer = DataExplorerRepo(self.session, self.logger)
        self._project_planner = ProjectPlannerRepo(self.session, self.logger)
        self._message = MessageRepo(self.session, self.logger)
        self._chat = ChatRepo(self.session, self.logger)
        self._project = ProjectRepo(self.session, self.logger)
        self._attachment = AttachmentRepo(self.session, self.logger)
        self._research_board = ResearchBoardRepo(self.session, self.logger)
        self._research_board_fragment = ResearchFragmentRepo(self.session, self.logger)
        self._inspect = InspectRepo(self.session, self.logger)
        self._audit = AuditRepo(self.session, self.logger)
        self.logger.debug("uow.begin")
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            if exc_type is not None:
                try:
                    await self.rollback()
                except Exception:
                    self.logger.exception(
                        "uow.rollback_failed", original_exc_type=exc_type.__name__
                    )
        finally:
            if self.session is not None:
                await self.session.close()
            self.session = None
            self._data_explorer = None
            self._project_planner = None
            self._chat = None
            self._message = None
            self._project = None
            self._attachment = None
            self._research_board = None
            self._research_board_fragment = None
            self._inspect = None
            self._audit = None
            self.logger.debug("uow.closed")

    async def commit(self) -> None:
        if self.session is None:
            raise RuntimeError("UnitOfWork не инициализирован")
        await self.session.commit()
        self.logger.debug("uow.commit")

    async def rollback(self) -> None:
        if self.session is None:
            raise RuntimeError("UnitOfWork не инициализирован")
        await self.session.rollback()
        self.logger.debug("uow.rollback")

    async def flush(self) -> None:
        if self.session is None:
            raise RuntimeError("UnitOfWork не инициализирован")
        await self.session.flush()
        self.logger.debug("uow.flush")
