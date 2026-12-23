from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.application.services.messages.common import build_inspect_payloads
from app.domain.entities.message import MessageDomain, MessageRole


@pytest.mark.asyncio
async def test_history_restores_data_explorer_instance():
    message = MessageDomain.create(
        uuid4(),
        MessageRole.ASSISTANT,
        "Открыть таблицу",
        {
            "type": "route",
            "decision": {
                "status": "matched",
                "app_id": "data_explorer",
                "manifest_version": "1.0.0",
            },
        },
    )
    inspect = Mock(
        id=uuid4(), instance_id=uuid4(), app_id="data_explorer", validation_ok=True
    )
    uow = Mock()
    uow.inspect.list_by_message_ids = AsyncMock(return_value={message.id: inspect})
    payloads = await build_inspect_payloads(uow, [message])
    assert payloads[message.id].instance_id == inspect.instance_id
    assert payloads[message.id].app_id == "data_explorer"
