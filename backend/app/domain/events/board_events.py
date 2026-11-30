from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from app.domain.common import utcnow


@dataclass
class BoardEvent:
    id: UUID
    board_id: UUID
    revision: int
    type: str
    actor: str
    payload: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)
