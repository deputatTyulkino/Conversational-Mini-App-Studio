from unittest.mock import Mock

from app.application.schemas.tool_router.tool_router_schema import (
    RouterInput,
    RouteStatus,
)
from app.application.services.messages.assistant_reply import build_assistant_reply
from app.application.services.tool_router.e5 import E5_ACTIONS, build_e5_decision
from app.domain.entities.chat import ChatDomain


def test_planner_confirmation_builds_reply_and_preserves_decision():
    scores = dict.fromkeys(E5_ACTIONS, 0.0)
    scores["project_planner"] = 0.8596259355545044
    decision = build_e5_decision(scores, {"project_planner": "1.0.0"})
    chat = ChatDomain.create()
    request = RouterInput(
        chat_id=chat.id,
        project_id=None,
        text="Мне нужно проверить план проекта, успеваю я или нет",
    )

    reply, route = build_assistant_reply(
        chat, Mock(return_value=decision), request, Mock()
    )

    assert route.status is RouteStatus.CONFIRMATION_REQUIRED
    assert "Project Planner" in reply.content
    assert reply.payload["decision"] == decision.model_dump(mode="json")
