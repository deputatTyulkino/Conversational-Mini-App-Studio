from app.application.schemas.entities.message import RoutePayload
from app.application.schemas.tool_router.tool_router_schema import (
    RouteDecision,
    RouteFallbackReason,
    RouterInput,
    RouteStatus,
)
from app.application.services.tool_router.e5 import E5ToolRouter
from app.domain.entities.chat import ChatDomain
from app.domain.entities.message import MessageDomain, MessageRole
from app.domain.logging.i_logger import ILogger

ASSISTANT_REPLIES = {
    RouteStatus.MATCHED: "Откройте и работайте в подходящем приложении",
    RouteStatus.CONFIRMATION_REQUIRED: (
        "Похоже, для этой задачи подойдёт {app_name}. Уточните, что вы хотите сделать в приложении."
    ),
    RouteStatus.AMBIGUOUS: "Уточните, с каким приложением хотите работать",
    RouteStatus.NONE: "Не удалось подобрать приложение",
}


def build_assistant_reply(
    chat: ChatDomain,
    tool_router: E5ToolRouter,
    route_input: RouterInput,
    logger: ILogger,
) -> tuple[MessageDomain, RouteDecision]:
    try:
        decision = tool_router(route_input)
        logger.info(
            f"Routed message: chat_id={chat.id}, app_id={decision.app_id}, "
            f"status={decision.status.value}, confidence={decision.confidence}"
        )
    except Exception:
        logger.exception(f"Failed to route message: chat_id={chat.id}")
        decision = RouteDecision(
            status=RouteStatus.NONE,
            confidence=0.0,
            fallback_reason=RouteFallbackReason.ROUTER_ERROR,
        )
    message = chat.add_message(
        role=MessageRole.ASSISTANT,
        content=ASSISTANT_REPLIES[decision.status].format(
            app_name=decision.app_id.replace("_", " ").title()
            if decision.app_id
            else ""
        ),
        payload=RoutePayload(decision=decision).model_dump(mode="json"),
    )
    return message, decision
