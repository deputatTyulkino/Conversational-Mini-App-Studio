import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from app.domain.entities.research_board.enums import BoardStatus
from app.infrastructure.db.config import Base
from sqlalchemy import (
    UUID,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.infrastructure.db.models.research_board.claim import ResearchClaimORM
    from app.infrastructure.db.models.research_board.event import ResearchBoardEventORM
    from app.infrastructure.db.models.research_board.evidence import ResearchEvidenceORM
    from app.infrastructure.db.models.research_board.source import ResearchSourceORM


class ResearchBoardORM(Base):
    __tablename__ = "research_boards"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    chat_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chats.id", ondelete="CASCADE"), nullable=False
    )
    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    status: Mapped[BoardStatus] = mapped_column(
        Enum(
            BoardStatus,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        server_default=text("'analyzing'"),
    )
    revision: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    is_frozen: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    sources: Mapped[list["ResearchSourceORM"]] = relationship(
        back_populates="board",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="raise",
        order_by="ResearchSourceORM.name",
    )
    claims: Mapped[list["ResearchClaimORM"]] = relationship(
        back_populates="board",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="raise",
        order_by="ResearchClaimORM.created_at",
    )
    evidence_items: Mapped[list["ResearchEvidenceORM"]] = relationship(
        back_populates="board",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="raise",
        order_by="ResearchEvidenceORM.created_at",
    )
    events: Mapped[list["ResearchBoardEventORM"]] = relationship(
        back_populates="board",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="raise",
        order_by="ResearchBoardEventORM.revision",
    )

    __table_args__ = (
        CheckConstraint("revision >= 1", name="revision_positive"),
        Index(
            "ix_research_boards_chat_id_created_at",
            "chat_id",
            text("created_at DESC"),
        ),
        Index(
            "ix_research_boards_chat_id_active",
            "chat_id",
            postgresql_where=text("NOT is_frozen"),
        ),
    )
