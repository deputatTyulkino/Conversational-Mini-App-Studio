import uuid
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

    @classmethod
    def create(
        cls,
        board_id: UUID,
        role: SourceRole,
        kind: SourceKind,
        name: str,
        attachment_id: UUID | None = None,
        url: str | None = None,
    ) -> "SourceDomain":
        return cls(
            id=uuid.uuid4(),
            board_id=board_id,
            role=role,
            kind=kind,
            name=name,
            attachment_id=attachment_id,
            url=url,
        )
