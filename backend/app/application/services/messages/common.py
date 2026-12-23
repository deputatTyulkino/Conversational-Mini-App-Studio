from collections.abc import Sequence
from typing import Any
from uuid import UUID

from app.application.schemas.entities.inspect import InspectPayload
from app.domain.entities.common import APP_IDS
from app.domain.entities.message import MessageDomain, MessageRole
from app.domain.interfaces.uow.uow_interface import IUnitOfWork


def _mini_app_decision(message: MessageDomain) -> dict[str, Any] | None:
    if message.role is not MessageRole.ASSISTANT:
        return None
    decision = (message.payload or {}).get("decision") or {}
    if decision.get("status") != "matched":
        return None
    if decision.get("app_id") not in (
        APP_IDS.RESEARCH_BOARD,
        APP_IDS.PROJECT_PLANNER,
        APP_IDS.DATA_EXPLORER,
    ):
        return None
    return decision


async def build_inspect_payloads(
    uow: IUnitOfWork, messages: Sequence[MessageDomain]
) -> dict[UUID, InspectPayload]:
    decisions = {m.id: d for m in messages if (d := _mini_app_decision(m))}
    if not decisions:
        return {}
    inspects = await uow.inspect.list_by_message_ids(list(decisions))

    result: dict[UUID, InspectPayload] = {}
    for message_id, decision in decisions.items():
        inspect = inspects.get(message_id)
        if (
            inspect is None
            or inspect.instance_id is None
            or inspect.app_id != decision["app_id"]
            or inspect.validation_ok is False
        ):
            continue
        result[message_id] = InspectPayload(
            inspect_id=inspect.id,
            app_id=decision["app_id"],
            manifest_version=decision["manifest_version"],
            instance_id=inspect.instance_id,
        )
    return result
