from dataclasses import dataclass
from uuid import UUID

from .enums import SourceKind, SourceRole


@dataclass
class SourceDomain:
    id: UUID
    board_id: UUID
    role: SourceRole
    kind: SourceKind
    name: str
    attachment_id: UUID | None = None
    url: str | None = None
