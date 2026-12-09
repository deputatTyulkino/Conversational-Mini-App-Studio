from collections.abc import Sequence
from typing import Any
from uuid import UUID

from app.application.schemas.entities.inspect import InspectPayload
from app.domain.entities.common import APP_IDS
from app.domain.entities.message import MessageDomain, MessageRole
from app.domain.interfaces.uow.uow_interface import IUnitOfWork


def _board_decision(message: MessageDomain) -> dict[str, Any] | None:
    if message.role is not MessageRole.ASSISTANT:
        return None
    decision = (message.payload or {}).get("decision") or {}
    if decision.get("status") != "matched":
        return None
    if decision.get("app_id") != APP_IDS.RESEARCH_BOARD.value:
        return None
    return decision


async def build_inspect_payloads(
    uow: IUnitOfWork, messages: Sequence[MessageDomain]
) -> dict[UUID, InspectPayload]:
    decisions = {m.id: d for m in messages if (d := _board_decision(m))}
    if not decisions:
        return {}
    boards = await uow.research_board.list_by_message_ids(list(decisions))
    inspects = await uow.inspect.list_by_instance_ids(
        [board.id for board in boards.values()]
    )

    result: dict[UUID, InspectPayload] = {}
    for message_id, decision in decisions.items():
        board = boards.get(message_id)
        inspect = inspects.get(board.id) if board else None
        if board is None or inspect is None:
            continue
        result[message_id] = InspectPayload(
            inspect_id=inspect.id,
            app_id=decision["app_id"],
            manifest_version=decision["manifest_version"],
            instance_id=board.id,
        )
    return result
