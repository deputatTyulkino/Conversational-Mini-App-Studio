from dataclasses import dataclass
from uuid import UUID

from app.domain.entities.data_explorer.table import Table


@dataclass(frozen=True)
class DatasetDomain:
    id: UUID
    chat_id: UUID
    message_id: UUID
    attachment_id: UUID
    table: Table
