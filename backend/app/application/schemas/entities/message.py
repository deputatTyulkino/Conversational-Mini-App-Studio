from collections.abc import Mapping
from datetime import datetime
from typing import Annotated, Any, Self
from uuid import UUID

from pydantic import (
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.application.schemas.common import InputSchema, ReadSchema
from app.application.schemas.entities.attachment import AttachmentRead
from app.application.schemas.entities.data_explorer import DatasetResult
from app.application.schemas.entities.inspect import InspectPayload
from app.application.schemas.entities.project_planner import PlanResultRead
from app.application.schemas.tool_router.tool_router_schema import RoutePayload
from app.domain.entities.message import MessageDomain, MessageRole

MessageContent = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=4000),
]


MAX_ATTACHMENTS_PER_MESSAGE = 10


def parse_message_payload(raw: Mapping[str, Any] | None) -> RoutePayload | None:
    if not raw:
        return None
    if raw.get("type") != "route":
        return None
    return RoutePayload.model_validate(raw)


class MessageRead(ReadSchema):
    id: UUID
    chat_id: UUID
    role: MessageRole
    content: str
    payload: RoutePayload | None = None
    created_at: datetime
    attachments: list[AttachmentRead] = Field(default_factory=list)
    inspect_payload: InspectPayload | None = None

    dataset_result: DatasetResult | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    planner_result: PlanResultRead | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @field_validator("payload", mode="before")
    @classmethod
    def _parse_payload(cls, value: Any) -> RoutePayload | None:
        if isinstance(value, RoutePayload):
            return value
        return parse_message_payload(value)


def to_message_read(
    message: MessageDomain, inspect_payload: InspectPayload | None = None
) -> MessageRead:
    result = None
    if message.payload and message.payload.get("type") == "project_planner_result":
        result = PlanResultRead.model_validate(message.payload)
    dataset = (
        DatasetResult.model_validate(message.payload)
        if message.payload and message.payload.get("type") == "dataset_result"
        else None
    )
    return MessageRead.model_validate(message).model_copy(
        update={
            "inspect_payload": inspect_payload,
            "planner_result": result,
            "dataset_result": dataset,
        }
    )


class MessageBase(InputSchema):
    content: MessageContent
    attachment_ids: list[UUID] = Field(
        default_factory=list, max_length=MAX_ATTACHMENTS_PER_MESSAGE
    )

    @field_validator("attachment_ids")
    @classmethod
    def _unique_ids(cls, value: list[UUID]) -> list[UUID]:
        if len(set(value)) != len(value):
            raise ValueError("attachment_ids must be unique")
        return value


class MessageCreate(MessageBase):
    client_message_id: UUID


class MessageUpdate(MessageBase): ...


class SendMessageResponse(ReadSchema):
    client_message_id: UUID | None = None
    user_message: MessageRead
    assistant_message: MessageRead

    @classmethod
    def build(
        cls,
        client_message_id: UUID | None,
        user_message: MessageDomain,
        assistant_message: MessageDomain,
        inspect_payload: InspectPayload | None,
    ) -> "SendMessageResponse":
        return cls(
            client_message_id=client_message_id,
            user_message=to_message_read(user_message),
            assistant_message=to_message_read(assistant_message, inspect_payload),
        )


class MessageListParams(InputSchema):
    limit: int = Field(default=100, ge=1, le=200)
    before_created_at: datetime | None = None
    before_id: UUID | None = None

    @model_validator(mode="after")
    def check_cursor_pair(self):
        if (self.before_created_at is None) != (self.before_id is None):
            raise ValueError("before_created_at и before_id нужно передавать вместе")
        return self


class MessagePage(ReadSchema):
    items: list[MessageRead]
    has_more: bool
    next_before_created_at: datetime | None = None
    next_before_id: UUID | None = None

    @classmethod
    def build(
        cls,
        messages: list[MessageDomain],
        limit: int,
        inspect_payloads: Mapping[UUID, InspectPayload],
    ) -> Self:
        has_more = len(messages) > limit
        page = messages[1:] if has_more else messages
        items = [to_message_read(m, inspect_payloads.get(m.id)) for m in page]
        oldest = items[0] if has_more else None
        return cls(
            items=items,
            has_more=has_more,
            next_before_created_at=oldest.created_at if oldest else None,
            next_before_id=oldest.id if oldest else None,
        )
