from typing import Literal
from uuid import UUID

from app.application.schemas.common import ReadSchema
from app.domain.entities.common import APP_IDS


class InspectPayload(ReadSchema):
    type: Literal["inspect"] = "inspect"
    inspect_id: UUID
    app_id: APP_IDS
    manifest_version: str
    instance_id: UUID
