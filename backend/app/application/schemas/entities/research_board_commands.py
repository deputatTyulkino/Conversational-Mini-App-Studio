from uuid import UUID

from app.application.schemas.common import ReadSchema
from app.application.schemas.entities.message import (
    AssistantMessageRead,
    MessageRead,
    parse_message_payload,
)
from app.application.schemas.entities.research_board import (
    BoardCommand,
    ResearchBoardRead,
)
from app.domain.entities.message import MessageDomain
from app.domain.entities.research_board.board import BoardSnapshot


class SubmitResearchBoardResultRequest(BoardCommand):
    user_client_message_id: UUID
    assistant_client_message_id: UUID


class SubmitResearchBoardResultResponse(ReadSchema):
    user_client_message_id: UUID
    assistant_client_message_id: UUID
    user_message: MessageRead
    assistant_message: AssistantMessageRead
    board: ResearchBoardRead

    @classmethod
    def build(
        cls,
        user_client_message_id: UUID,
        assistant_client_message_id: UUID,
        user_message: MessageDomain,
        assistant_message: MessageDomain,
        snapshot: BoardSnapshot,
    ) -> "SubmitResearchBoardResultResponse":
        return cls(
            user_client_message_id=user_client_message_id,
            assistant_client_message_id=assistant_client_message_id,
            user_message=MessageRead.model_validate(user_message),
            assistant_message=AssistantMessageRead(
                id=assistant_message.id,
                chat_id=assistant_message.chat_id,
                role=assistant_message.role,
                content=assistant_message.content,
                payload=parse_message_payload(assistant_message.payload),
                created_at=assistant_message.created_at,
                inspect_payload=None,
            ),
            board=ResearchBoardRead.build(snapshot),
        )
