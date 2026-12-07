from typing import Annotated
from uuid import UUID

from app.application.schemas.entities.research_board import (
    AddClaimRequest,
    DeleteClaimCommand,
    ResearchBoardRead,
    ResearchBoardRefRead,
    ResearchBoardRevisionRead,
    ResearchClaimCreatedRead,
    ResearchEvidenceMutationRead,
    ReviewRequest,
)
from app.application.schemas.entities.research_board_commands import (
    SubmitResearchBoardResultRequest,
    SubmitResearchBoardResultResponse,
)
from app.application.services.research_board.command.claims.create_claim import (
    CreateClaim,
)
from app.application.services.research_board.command.claims.delete_claim import (
    DeleteClaim,
)
from app.application.services.research_board.command.evidence.review_evidence import (
    ReviewEvidence,
)
from app.application.services.research_board.command.submit_research_board_res import (
    SubmitResearchBoardResult,
)
from app.application.services.research_board.queries.get_research_board import (
    GetResearchBoard,
)
from app.application.services.research_board.queries.get_research_board_ref import (
    GetResearchBoardRef,
)
from app.infrastructure.dependencies.entities.research_board.claims.create_claim import (
    get_creator_claim,
)
from app.infrastructure.dependencies.entities.research_board.claims.delete_claim import (
    get_delete_claim,
)
from app.infrastructure.dependencies.entities.research_board.command.submit_research_board import (
    get_submit_research_board,
)
from app.infrastructure.dependencies.entities.research_board.evidence.review_evidence import (
    get_review_evidence,
)
from app.infrastructure.dependencies.entities.research_board.queries.get_ref_research_board import (
    get_ref_research_board_service,
)
from app.infrastructure.dependencies.entities.research_board.queries.get_research_board import (
    get_research_board_service,
)
from app.presentation.api.schemas.responses import SuccessResponse
from fastapi import APIRouter, Depends, status

router = APIRouter(
    prefix="/{message_id}/research-board/{board_id}",
)


@router.get(
    "",
    response_model=SuccessResponse[ResearchBoardRead],
    status_code=status.HTTP_200_OK,
    tags=["research-board"],
)
async def get_research_board_endpoint(
    chat_id: UUID,
    message_id: UUID,
    board_id: UUID,
    get_board: Annotated[GetResearchBoard, Depends(get_research_board_service)],
):
    data = await get_board(chat_id, message_id, board_id)
    return SuccessResponse(data=data)


@router.get(
    "/ref",
    response_model=SuccessResponse[ResearchBoardRefRead],
    status_code=status.HTTP_200_OK,
    tags=["research-board"],
)
async def get_ref_research_board_endpoint(
    chat_id: UUID,
    message_id: UUID,
    board_id: UUID,
    get_ref_board: Annotated[
        GetResearchBoardRef, Depends(get_ref_research_board_service)
    ],
):
    data = await get_ref_board(chat_id, message_id, board_id)
    return SuccessResponse(data=data)


@router.post(
    "",
    response_model=SuccessResponse[SubmitResearchBoardResultResponse],
    status_code=status.HTTP_201_CREATED,
    tags=["research-board"],
)
async def submit_research_board_result_endpoint(
    chat_id: UUID,
    message_id: UUID,
    board_id: UUID,
    submit_board_result: Annotated[
        SubmitResearchBoardResult, Depends(get_submit_research_board)
    ],
    board_data: SubmitResearchBoardResultRequest,
):
    data = await submit_board_result(chat_id, message_id, board_id, board_data)
    return SuccessResponse(data=data)


@router.post(
    "/claims",
    response_model=SuccessResponse[ResearchClaimCreatedRead],
    status_code=status.HTTP_201_CREATED,
    tags=["research-board"],
)
async def create_claim_endpoint(
    chat_id: UUID,
    message_id: UUID,
    board_id: UUID,
    claim_data: AddClaimRequest,
    create_claim: Annotated[CreateClaim, Depends(get_creator_claim)],
):
    data = await create_claim(chat_id, message_id, board_id, claim_data)
    return SuccessResponse(data=data)


@router.delete(
    "/claims/{claim_id}",
    response_model=SuccessResponse[ResearchBoardRevisionRead],
    status_code=status.HTTP_200_OK,
    tags=["research-board"],
)
async def delete_claim_endpoint(
    chat_id: UUID,
    message_id: UUID,
    board_id: UUID,
    claim_id: UUID,
    claim_data: DeleteClaimCommand,
    delete_claim: Annotated[DeleteClaim, Depends(get_delete_claim)],
):
    data = await delete_claim(chat_id, message_id, board_id, claim_id, claim_data)
    return SuccessResponse(data=data)


@router.patch(
    "/evidence/{evidence_id}",
    response_model=SuccessResponse[ResearchEvidenceMutationRead],
    status_code=status.HTTP_201_CREATED,
    tags=["research-board"],
)
async def review_evidence_endpoint(
    chat_id: UUID,
    message_id: UUID,
    board_id: UUID,
    evidence_id: UUID,
    evidence_data: ReviewRequest,
    review_evidence: Annotated[ReviewEvidence, Depends(get_review_evidence)],
):
    data = await review_evidence(
        chat_id, message_id, board_id, evidence_id, evidence_data
    )
    return SuccessResponse(data=data)
