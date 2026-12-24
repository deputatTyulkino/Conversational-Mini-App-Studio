import re

from app.application.schemas.entities.data_explorer import DatasetResult
from app.application.services.data_explorer.command.submit_result import result_text
from app.domain.entities.chat import ChatDomain
from app.domain.entities.message import MessageDomain, MessageRole
from app.domain.interfaces.entities.message import IMessageRepo


async def dataset_followup(
    chat: ChatDomain, message: MessageDomain, repo: IMessageRepo
) -> MessageDomain | None:
    if message.attachments:
        return None
    match = re.fullmatch(
        r"(?:а\s+)?(?:если\s+|при\s+)?(?:скидк[ае]\s+)?(\d{1,3})\s*%\s*[?!.]?",
        message.content.strip(),
        re.IGNORECASE,
    )
    if not match or int(match[1]) > 100:
        return None
    previous = await repo.list_by_chat(chat.id, 1, message.created_at, message.id)
    if not previous or previous[-1].role != MessageRole.ASSISTANT:
        return None
    payload = previous[-1].payload or {}
    if payload.get("type") != "dataset_result":
        return None
    result = DatasetResult.model_validate(payload)
    if not result.scenario.metric:
        return None
    result.scenario.discount = int(match[1])
    result.adjusted = result.total * (1 - result.scenario.discount / 100)
    return chat.add_message(
        role=MessageRole.ASSISTANT,
        content=result_text(result),
        payload={"type": "dataset_result", **result.model_dump(mode="json")},
    )
