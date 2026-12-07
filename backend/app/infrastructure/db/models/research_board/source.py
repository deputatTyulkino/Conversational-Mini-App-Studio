import uuid
from typing import TYPE_CHECKING

from app.domain.entities.research_board.enums import SourceKind, SourceRole
from app.infrastructure.db.config import Base
from app.infrastructure.storage.local_file_storage import MAX_ORIGINAL_NAME_LENGTH
from sqlalchemy import (
    UUID,
    CheckConstraint,
    Enum,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.infrastructure.db.models.research_board.board import ResearchBoardORM
    from app.infrastructure.db.models.research_board.fragment import ResearchFragmentORM


class ResearchSourceORM(Base):
    __tablename__ = "research_sources"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_boards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attachment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("attachments.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(MAX_ORIGINAL_NAME_LENGTH), nullable=False)
    role: Mapped[SourceRole] = mapped_column(
        Enum(
            SourceRole,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    kind: Mapped[SourceKind] = mapped_column(
        Enum(
            SourceKind,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    url: Mapped[str | None] = mapped_column(Text, nullable=True)

    board: Mapped["ResearchBoardORM"] = relationship(
        back_populates="sources", lazy="raise"
    )
    fragments: Mapped[list["ResearchFragmentORM"]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="raise",
        order_by="ResearchFragmentORM.order",
    )

    __table_args__ = (
        CheckConstraint("kind <> 'web' OR url IS NOT NULL", name="web_has_url"),
        UniqueConstraint(
            "board_id", "attachment_id", name="uq_research_sources_board_attachment"
        ),
    )
