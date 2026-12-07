from dataclasses import dataclass
from uuid import UUID


@dataclass
class FragmentDomain:
    id: UUID
    source_id: UUID
    order: int
    paragraph_index: int
    heading: str | None
    start: int
    end: int
    text: str
    page: int | None = None
