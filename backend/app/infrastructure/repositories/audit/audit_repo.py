from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.audit import AuditDomain, AuditKind
from app.domain.interfaces.audit.audit_interface import IAuditRepo
from app.domain.logging.i_logger import ILogger
from app.infrastructure.db.models.audit import AuditORM
from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession


class AuditRepo(IAuditRepo):
    def __init__(self, session: AsyncSession, logger: ILogger):
        self.session = session
        self.logger = logger

    @staticmethod
    def _to_domain_model(audit: AuditORM) -> AuditDomain:
        return AuditDomain(
            id=audit.id,
            app_id=audit.app_id,
            kind=audit.kind,
            action=audit.action,
            actor=audit.actor,
            confirmed=audit.confirmed,
            inspect_id=audit.inspect_id,
            instance_id=audit.instance_id,
            revision=audit.revision,
            details=audit.details,
            created_at=audit.created_at,
            chat_id=audit.chat_id,
            requires_confirmation=audit.requires_confirmation,
        )

    @staticmethod
    def _to_orm_model(audit: AuditDomain) -> AuditORM:
        return AuditORM(
            id=audit.id,
            app_id=audit.app_id,
            kind=audit.kind,
            action=audit.action,
            actor=audit.actor,
            confirmed=audit.confirmed,
            inspect_id=audit.inspect_id,
            instance_id=audit.instance_id,
            revision=audit.revision,
            details=audit.details,
            created_at=audit.created_at,
            chat_id=audit.chat_id,
            requires_confirmation=audit.requires_confirmation,
        )

    async def add(self, audit: AuditDomain) -> None:
        self.session.add(self._to_orm_model(audit))
        await self.session.flush()
        self.logger.info(
            f"Audit добавлен: id={audit.id}, kind={audit.kind}, action={audit.action}, "
            f"chat_id={audit.chat_id}, instance_id={audit.instance_id}, "
            f"revision={audit.revision}, confirmed={audit.confirmed}"
        )

    async def list_by_instance(
        self,
        instance_id: UUID,
        limit: int,
        offset: int = 0,
        kinds: Sequence[AuditKind] | None = None,
    ) -> list[AuditDomain]:
        filters: list[ColumnElement[bool]] = [AuditORM.instance_id == instance_id]
        if kinds is not None:
            filters.append(AuditORM.kind.in_(kinds))
        query = (
            select(AuditORM)
            .filter(*filters)
            .order_by(AuditORM.created_at.desc(), AuditORM.id.desc())
            .limit(limit)
            .offset(offset)
        )
        audits = (await self.session.scalars(query)).all()
        if not audits:
            kinds_label = [kind.value for kind in kinds] if kinds is not None else None
            self.logger.debug(
                f"Audit не найден: instance_id={instance_id}, kinds={kinds_label}, "
                f"limit={limit}, offset={offset}"
            )
            return []
        return [self._to_domain_model(a) for a in audits]

    async def list_by_chat(
        self, chat_id: UUID, limit: int, offset: int = 0
    ) -> list[AuditDomain]:
        query = (
            select(AuditORM)
            .filter(AuditORM.chat_id == chat_id)
            .order_by(AuditORM.created_at.desc(), AuditORM.id.desc())
            .limit(limit)
            .offset(offset)
        )
        audits = (await self.session.scalars(query)).all()
        if not audits:
            self.logger.debug(
                f"Audit не найден: chat_id={chat_id}, limit={limit}, offset={offset}"
            )
            return []
        return [self._to_domain_model(a) for a in audits]
