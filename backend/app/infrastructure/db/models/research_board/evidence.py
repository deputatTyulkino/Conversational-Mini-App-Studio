import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from app.domain.entities.research_board.enums import (
    EvidenceRelation,
    Origin,
    ReviewStatus,
)
from app.infrastructure.db.config import Base
from sqlalchemy import (
    UUID,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.infrastructure.db.models.research_board.board import ResearchBoardORM
    from app.infrastructure.db.models.research_board.claim import ResearchClaimORM
    from app.infrastructure.db.models.research_board.fragment import ResearchFragmentORM


class ResearchEvidenceORM(Base):
    __tablename__ = "research_evidence"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_boards.id", ondelete="CASCADE"), nullable=False
    )
    claim_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_claims.id", ondelete="CASCADE"), nullable=False
    )
    fragment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_fragments.id", ondelete="CASCADE"), nullable=False
    )
    relation: Mapped[EvidenceRelation] = mapped_column(
        Enum(
            EvidenceRelation,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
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
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    scores: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    produced_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    board: Mapped["ResearchBoardORM"] = relationship(
        back_populates="evidence_items", lazy="raise"
    )
    claim: Mapped["ResearchClaimORM"] = relationship(
        back_populates="evidence_items", lazy="raise"
    )
    fragment: Mapped["ResearchFragmentORM"] = relationship(lazy="raise")

    __table_args__ = (
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="confidence_range",
        ),
        UniqueConstraint(
            "claim_id",
            "fragment_id",
            "relation",
            name="uq_research_evidence_claim_fragment_relation",
        ),
        Index("ix_research_evidence_board_id_status", "board_id", "status"),
        Index("ix_research_evidence_claim_id", "claim_id"),
        Index("ix_research_evidence_fragment_id", "fragment_id"),
    )
