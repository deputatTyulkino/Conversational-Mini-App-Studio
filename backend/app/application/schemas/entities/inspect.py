from typing import Literal
from uuid import UUID

from app.application.schemas.common import ReadSchema
from app.application.schemas.entities.base import AppId


class InspectPayload(ReadSchema):
    type: Literal["inspect"] = "inspect"
    inspect_id: UUID
    app_id: AppId
    manifest_version: str
    instance_id: UUID
