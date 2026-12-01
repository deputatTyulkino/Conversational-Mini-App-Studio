import uuid
from datetime import datetime
from typing import Any

from app.domain.entities.audit import AuditKind
from app.infrastructure.db.config import Base
from sqlalchemy import (
    UUID,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column


class AuditORM(Base):
    __tablename__ = "audit"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    chat_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("chats.id", ondelete="SET NULL"), nullable=True
    )
    inspect_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("inspect.id", ondelete="SET NULL"), nullable=True
    )
    app_id: Mapped[str] = mapped_column(String(64), nullable=False)
    instance_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    kind: Mapped[AuditKind] = mapped_column(
        Enum(
            AuditKind,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("length(trim(action)) > 0", name="action_not_empty"),
        Index("ix_audit_chat_id_created_at", "chat_id", text("created_at DESC")),
        Index(
            "ix_audit_instance_id_created_at",
            "instance_id",
            text("created_at DESC"),
        ),
    )
