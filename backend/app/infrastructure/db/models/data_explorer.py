from uuid import UUID

from app.infrastructure.db.config import Base
from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column


class DatasetORM(Base):
    __tablename__ = "data_explorer_datasets"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    chat_id: Mapped[UUID] = mapped_column(ForeignKey("chats.id", ondelete="CASCADE"))
    message_id: Mapped[UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), unique=True
    )
    # Keep the source ID in the snapshot if the user later removes the attachment.
    attachment_id: Mapped[UUID]
    columns: Mapped[list[dict[str, str]]] = mapped_column(JSONB)
    rows: Mapped[list[list[str | int | float | None]]] = mapped_column(JSONB)
