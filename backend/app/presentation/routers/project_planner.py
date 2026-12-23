from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.application.schemas.entities.message import SendMessageResponse
from app.application.schemas.entities.project_planner import (
    AddPlanTask,
    PlanRead,
    SetPlanDates,
    UpdatePlanTask,
)
from app.application.services.project_planner.command.edit_plan import (
    AddPlanTaskService,
    SetPlanDatesService,
    UpdatePlanTaskService,
)
from app.application.services.project_planner.command.submit_plan import (
    SubmitPlanResult,
)
from app.application.services.project_planner.queries.get_plan import GetPlan
from app.infrastructure.dependencies.entities.project_planner import (
    get_add_plan_task,
    get_plan_service,
    get_set_plan_dates,
    get_submit_plan_result,
    get_update_plan_task,
)
from app.presentation.api.schemas.responses import SuccessResponse

router = APIRouter(prefix="/{message_id}/project-planner/{plan_id}")


@router.get(
    "",
    name="read_plan",
    response_model=SuccessResponse[PlanRead],
    status_code=status.HTTP_200_OK,
    tags=["project-planner"],
)
async def get_plan_endpoint(
    chat_id: UUID,
    message_id: UUID,
    plan_id: UUID,
    get_plan: Annotated[GetPlan, Depends(get_plan_service)],
):
    data = await get_plan(chat_id, message_id, plan_id)
    return SuccessResponse(data=data)


@router.put(
    "/dates",
    name="set_dates",
    response_model=SuccessResponse[PlanRead],
    status_code=status.HTTP_200_OK,
    tags=["project-planner"],
)
async def set_plan_dates_endpoint(
    chat_id: UUID,
    message_id: UUID,
    plan_id: UUID,
    plan_data: SetPlanDates,
    set_plan_dates: Annotated[SetPlanDatesService, Depends(get_set_plan_dates)],
):
    data = await set_plan_dates(chat_id, message_id, plan_id, plan_data)
    return SuccessResponse(data=data)


@router.post(
    "/tasks",
    name="add_task",
    response_model=SuccessResponse[PlanRead],
    status_code=status.HTTP_201_CREATED,
    tags=["project-planner"],
)
async def add_plan_task_endpoint(
    chat_id: UUID,
    message_id: UUID,
    plan_id: UUID,
    task_data: AddPlanTask,
    add_plan_task: Annotated[AddPlanTaskService, Depends(get_add_plan_task)],
):
    data = await add_plan_task(chat_id, message_id, plan_id, task_data)
    return SuccessResponse(data=data)


@router.put(
    "/tasks/{task_id}",
    name="update_task",
    response_model=SuccessResponse[PlanRead],
    status_code=status.HTTP_200_OK,
    tags=["project-planner"],
)
async def update_plan_task_endpoint(
    chat_id: UUID,
    message_id: UUID,
    plan_id: UUID,
    task_id: UUID,
    task_data: UpdatePlanTask,
    update_plan_task: Annotated[UpdatePlanTaskService, Depends(get_update_plan_task)],
):
    data = await update_plan_task(chat_id, message_id, plan_id, task_id, task_data)
    return SuccessResponse(data=data)


@router.post(
    "/result",
    name="submit_result",
    response_model=SuccessResponse[SendMessageResponse],
    status_code=status.HTTP_201_CREATED,
    tags=["project-planner"],
)
async def submit_plan_result_endpoint(
    chat_id: UUID,
    message_id: UUID,
    plan_id: UUID,
    submit_plan_result: Annotated[SubmitPlanResult, Depends(get_submit_plan_result)],
):
    data = await submit_plan_result(chat_id, message_id, plan_id)
    return SuccessResponse(data=data)
