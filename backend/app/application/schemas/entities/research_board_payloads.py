from typing import Literal
from uuid import UUID

from app.application.schemas.common import ReadSchema
from app.application.schemas.entities.research_board import ResearchBoardSummaryRead
from app.domain.entities.common import APP_IDS
from app.domain.entities.research_board.enums import EvidenceRelation
from app.domain.entities.research_board.services import ClaimVerdict
from pydantic import Field


class ResearchBoardResultEvidence(ReadSchema):
    relation: EvidenceRelation
    source_name: str
    fragment_id: UUID
    quote: str


class ResearchBoardResultClaim(ReadSchema):
    claim_id: UUID
    text: str
    verdict: ClaimVerdict
    evidence: list[ResearchBoardResultEvidence] = Field(default_factory=list)


class ResearchBoardResultPayload(ReadSchema):
    type: Literal["research_board_result"] = "research_board_result"
    app_id: APP_IDS = APP_IDS.RESEARCH_BOARD
    board_id: UUID
    revision: int = Field(ge=1)
    summary: ResearchBoardSummaryRead
    claims: list[ResearchBoardResultClaim] = Field(default_factory=list)
