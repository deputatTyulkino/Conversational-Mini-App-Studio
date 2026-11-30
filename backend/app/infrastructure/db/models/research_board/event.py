import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from app.infrastructure.db.config import Base
from sqlalchemy import UUID, DateTime, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.infrastructure.db.models.research_board.board import ResearchBoardORM


class ResearchBoardEventORM(Base):
    __tablename__ = "research_board_events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_boards.id", ondelete="CASCADE"), nullable=False
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    board: Mapped["ResearchBoardORM"] = relationship(
        back_populates="events", lazy="raise"
    )

    __table_args__ = (
        Index("ix_research_board_events_board_id_revision", "board_id", "revision"),
    )
