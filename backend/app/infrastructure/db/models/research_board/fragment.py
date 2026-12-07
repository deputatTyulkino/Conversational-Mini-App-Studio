import uuid
from typing import TYPE_CHECKING

from app.infrastructure.db.config import Base
from sqlalchemy import (
    ARRAY,
    UUID,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.infrastructure.db.models.research_board.source import ResearchSourceORM


class ResearchFragmentORM(Base):
    __tablename__ = "research_fragments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_sources.id", ondelete="CASCADE"), nullable=False
    )
    order: Mapped[int] = mapped_column("order_index", Integer, nullable=False)
    paragraph_index: Mapped[int] = mapped_column(Integer, nullable=False)
    heading: Mapped[str | None] = mapped_column(String, nullable=True)
    start: Mapped[int] = mapped_column("start_offset", Integer, nullable=False)
    end: Mapped[int] = mapped_column("end_offset", Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(ARRAY(Float), nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(100), nullable=True)

    source: Mapped["ResearchSourceORM"] = relationship(
        back_populates="fragments", lazy="raise"
    )

    __table_args__ = (
        CheckConstraint(
            "start_offset >= 0 AND end_offset > start_offset", name="offsets_valid"
        ),
        UniqueConstraint(
            "source_id", "order_index", name="uq_research_fragments_order"
        ),
    )
