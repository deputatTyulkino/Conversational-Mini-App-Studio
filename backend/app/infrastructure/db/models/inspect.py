import uuid
from datetime import datetime
from typing import Any

from app.domain.entities.inspect import InspectStatus, RouteMethod
from app.infrastructure.db.config import Base
from sqlalchemy import (
    UUID,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column


class InspectORM(Base):
    __tablename__ = "inspects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    chat_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chats.id", ondelete="CASCADE"), nullable=False
    )
    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    app_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    instance_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    status: Mapped[InspectStatus] = mapped_column(
        Enum(
            InspectStatus,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    route_method: Mapped[RouteMethod] = mapped_column(
        Enum(
            RouteMethod,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    route_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    route_details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    params: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    validation_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    validation_errors: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "route_confidence IS NULL OR (route_confidence >= 0 AND route_confidence <= 1)",
            name="route_confidence_range",
        ),
        CheckConstraint(
            "(app_id IS NULL) = (status = 'no_match')",
            name="no_match_without_app",
        ),
        Index("ix_inspects_chat_id_created_at", "chat_id", text("created_at DESC")),
        Index(
            "ix_inspects_instance_id",
            "instance_id",
            postgresql_where=text("instance_id IS NOT NULL"),
        ),
    )
