from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from app.domain.common import utcnow


class AuditKind(StrEnum):
    DELETE = "delete"
    BULK_CHANGE = "bulk_change"
    EXPORT = "export"


@dataclass(frozen=True)
class AuditDomain:
    id: UUID
    app_id: str
    kind: AuditKind
    action: str
    actor: str
    confirmed: bool
    chat_id: UUID | None = None
    inspect_id: UUID | None = None
    instance_id: UUID | None = None
    details: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)
