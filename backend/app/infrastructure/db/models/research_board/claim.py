import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from app.domain.entities.research_board.enums import Origin, ReviewStatus
from app.infrastructure.db.config import Base
from sqlalchemy import (
    UUID,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.infrastructure.db.models.research_board.board import ResearchBoardORM
    from app.infrastructure.db.models.research_board.evidence import ResearchEvidenceORM
    from app.infrastructure.db.models.research_board.fragment import ResearchFragmentORM


class ResearchClaimORM(Base):
    __tablename__ = "research_claims"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_boards.id", ondelete="CASCADE"), nullable=False
    )
    fragment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("research_fragments.id", ondelete="SET NULL"), nullable=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    origin: Mapped[Origin] = mapped_column(
        Enum(
            Origin,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    status: Mapped[ReviewStatus] = mapped_column(
        Enum(
            ReviewStatus,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    start: Mapped[int | None] = mapped_column("start_offset", Integer, nullable=True)
    end: Mapped[int | None] = mapped_column("end_offset", Integer, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    produced_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    board: Mapped["ResearchBoardORM"] = relationship(
        back_populates="claims", lazy="raise"
    )
    fragment: Mapped["ResearchFragmentORM | None"] = relationship(lazy="raise")
    evidence_items: Mapped[list["ResearchEvidenceORM"]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="raise",
        order_by="ResearchEvidenceORM.created_at",
    )

    __table_args__ = (
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="confidence_range",
        ),
        CheckConstraint("length(trim(text)) > 0", name="text_not_empty"),
        Index("ix_research_claims_board_id_status", "board_id", "status"),
    )
