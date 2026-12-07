from dataclasses import dataclass
from uuid import UUID

from app.domain.entities.inspect import RouteMethod


@dataclass(frozen=True)
class LaunchContext:
    inspect_id: UUID
    instance_id: UUID
    chat_id: UUID
    user_message_id: UUID
    assistant_message_id: UUID
    attachment_ids: list[UUID]
    app_id: str | None = None
    route_confidence: float | None = None
    route_method: RouteMethod = RouteMethod.RULES
