from typing import Annotated
from uuid import UUID

from app.application.schemas.entities.data_explorer import (
    DataExplorerRead,
    DataExplorerViewRequest,
)
from app.application.services.data_explorer.queries.get_data_explorer import (
    GetDataExplorer,
)
from app.infrastructure.dependencies.entities.data_explorer import (
    get_data_explorer_query,
)
from app.presentation.api.schemas.responses import SuccessResponse
from fastapi import APIRouter, Depends, status

router = APIRouter(
    prefix="/{message_id}/data-explorer/{dataset_id}", tags=["data-explorer"]
)


@router.get(
    "", response_model=SuccessResponse[DataExplorerRead], status_code=status.HTTP_200_OK
)
async def get_data_explorer_endpoint(
    chat_id: UUID,
    message_id: UUID,
    dataset_id: UUID,
    query: Annotated[GetDataExplorer, Depends(get_data_explorer_query)],
) -> SuccessResponse[DataExplorerRead]:
    data = await query(chat_id, dataset_id, message_id=message_id)
    return SuccessResponse(data=data)


@router.post(
    "/view",
    response_model=SuccessResponse[DataExplorerRead],
    status_code=status.HTTP_200_OK,
)
async def get_data_explorer_view_endpoint(
    chat_id: UUID,
    message_id: UUID,
    dataset_id: UUID,
    settings: DataExplorerViewRequest,
    query: Annotated[GetDataExplorer, Depends(get_data_explorer_query)],
) -> SuccessResponse[DataExplorerRead]:
    data = await query(chat_id, dataset_id, settings, message_id=message_id)
    return SuccessResponse(data=data)
