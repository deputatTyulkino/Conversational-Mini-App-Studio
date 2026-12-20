from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.inspect import InspectDomain
from app.domain.interfaces.inspect.inspect_interface import IInspectRepo
from app.domain.logging.i_logger import ILogger
from app.infrastructure.db.models.inspect import InspectORM
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession


class InspectRepo(IInspectRepo):
    def __init__(self, session: AsyncSession, logger: ILogger):
        self.session = session
        self.logger = logger

    @staticmethod
    def _to_domain_model(inspect: InspectORM) -> InspectDomain:
        return InspectDomain(
            id=inspect.id,
            chat_id=inspect.chat_id,
            message_id=inspect.message_id,
            status=inspect.status,
            route_method=inspect.route_method,
            route_confidence=inspect.route_confidence,
            route_details=inspect.route_details,
            app_id=inspect.app_id,
            instance_id=inspect.instance_id,
            params=inspect.params,
            validation_ok=inspect.validation_ok,
            validation_errors=inspect.validation_errors,
            result=inspect.result,
            created_at=inspect.created_at,
            updated_at=inspect.updated_at,
        )

    @staticmethod
    def _to_orm_model(inspect: InspectDomain) -> InspectORM:
        return InspectORM(
            id=inspect.id,
            chat_id=inspect.chat_id,
            message_id=inspect.message_id,
            status=inspect.status,
            route_method=inspect.route_method,
            route_confidence=inspect.route_confidence,
            route_details=inspect.route_details,
            app_id=inspect.app_id,
            instance_id=inspect.instance_id,
            params=inspect.params,
            validation_ok=inspect.validation_ok,
            validation_errors=inspect.validation_errors,
            result=inspect.result,
            created_at=inspect.created_at,
            updated_at=inspect.updated_at,
        )

    async def start(self, inspect: InspectDomain) -> None:
        self.session.add(self._to_orm_model(inspect))
        await self.session.flush()
        self.logger.debug(
            f"Inspect started: inspect_id={inspect.id}, chat_id={inspect.chat_id}, "
            f"message_id={inspect.message_id}, status={inspect.status}"
        )

    async def update(self, inspect: InspectDomain) -> None:
        stmt = (
            update(InspectORM)
            .filter(InspectORM.id == inspect.id)
            .values(
                status=inspect.status,
                route_method=inspect.route_method,
                route_confidence=inspect.route_confidence,
                route_details=inspect.route_details,
                app_id=inspect.app_id,
                instance_id=inspect.instance_id,
                params=inspect.params,
                validation_ok=inspect.validation_ok,
                validation_errors=inspect.validation_errors,
                result=inspect.result,
                updated_at=inspect.updated_at,
            )
            .returning(InspectORM.id)
        )
        updated_id = (await self.session.execute(stmt)).scalar_one_or_none()
        if updated_id is None:
            self.logger.warning(
                f"Inspect update missed, not found: inspect_id={inspect.id}"
            )
            return
        self.logger.debug(
            f"Inspect updated: inspect_id={inspect.id}, status={inspect.status}, "
            f"app_id={inspect.app_id}, validation_ok={inspect.validation_ok}"
        )

    async def get_for_update(self, inspect_id: UUID) -> InspectDomain | None:
        query = select(InspectORM).where(InspectORM.id == inspect_id).with_for_update()
        row = (await self.session.execute(query)).scalar_one_or_none()
        return self._to_domain_model(row) if row is not None else None

    async def get(self, inspect_id: UUID) -> InspectDomain | None:
        query = select(InspectORM).filter(InspectORM.id == inspect_id)
        inspect = (await self.session.execute(query)).scalar_one_or_none()
        if inspect is None:
            self.logger.debug(f"Inspect not found: inspect_id={inspect_id}")
            return None
        return self._to_domain_model(inspect)

    async def get_by_message(self, message_id: UUID) -> InspectDomain | None:
        query = select(InspectORM).filter(InspectORM.message_id == message_id)
        inspect = (await self.session.execute(query)).scalar_one_or_none()
        if inspect is None:
            self.logger.debug(f"Inspect not found: message_id={message_id}")
            return None
        return self._to_domain_model(inspect)

    async def list_by_instance_ids(
        self, instance_ids: Sequence[UUID]
    ) -> dict[UUID | None, InspectDomain]:
        if not instance_ids:
            return {}
        stmt = (
            select(InspectORM)
            .where(InspectORM.instance_id.in_(instance_ids))
            .order_by(InspectORM.created_at)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return {row.instance_id: self._to_domain_model(row) for row in rows}

    async def list_by_message_ids(
        self, message_ids: Sequence[UUID]
    ) -> dict[UUID, InspectDomain]:
        stmt = select(InspectORM).where(InspectORM.message_id.in_(message_ids))
        rows = (await self.session.scalars(stmt)).all()
        return {row.message_id: self._to_domain_model(row) for row in rows}
