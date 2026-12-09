from uuid import UUID

from app.application.schemas.common import ReadSchema
from app.application.schemas.entities.inspect import InspectPayload
from app.application.schemas.entities.message import (
    MessageRead,
    to_message_read,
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
    assistant_message: MessageRead
    board: ResearchBoardRead

    @classmethod
    def build(
        cls,
        user_client_message_id: UUID,
        assistant_client_message_id: UUID,
        user_message: MessageDomain,
        assistant_message: MessageDomain,
        snapshot: BoardSnapshot,
        inspect_payload: InspectPayload | None = None,
    ) -> "SubmitResearchBoardResultResponse":
        return cls(
            user_client_message_id=user_client_message_id,
            assistant_client_message_id=assistant_client_message_id,
            user_message=to_message_read(user_message),
            assistant_message=to_message_read(assistant_message, inspect_payload),
            board=ResearchBoardRead.build(snapshot),
        )
