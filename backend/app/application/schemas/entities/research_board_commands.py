from uuid import UUID

from app.application.schemas.common import ReadSchema
from app.application.schemas.entities.message import MessageRead
from app.application.schemas.entities.research_board import (
    BoardCommand,
    ResearchBoardRead,
)
from app.domain.entities.message import MessageDomain
from app.domain.entities.research_board.board import BoardSnapshot


class SubmitResearchBoardResultRequest(BoardCommand):
    client_message_id: UUID


class SubmitResearchBoardResultResponse(ReadSchema):
    client_message_id: UUID
    message: MessageRead
    board: ResearchBoardRead

    @classmethod
    def build(
        cls,
        client_message_id: UUID,
        message: MessageDomain,
        snapshot: BoardSnapshot,
    ) -> "SubmitResearchBoardResultResponse":
        return cls(
            client_message_id=client_message_id,
            message=MessageRead.model_validate(message),
            board=ResearchBoardRead.build(snapshot),
        )
