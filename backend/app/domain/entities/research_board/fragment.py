from dataclasses import dataclass
from uuid import UUID


@dataclass
class Fragment:
    id: UUID
    source_id: UUID
    order: int
    paragraph_index: int
    start: int
    end: int
    text: str
    page: int | None = None
