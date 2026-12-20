from typing import Annotated

from app.application.services.project_planner.command.edit_plan import (
    AddPlanTaskService,
    SetPlanDatesService,
    UpdatePlanTaskService,
)
from app.application.services.project_planner.command.planner_launcher import (
    ProjectPlannerLauncher,
)
from app.application.services.project_planner.command.submit_plan import (
    SubmitPlanResult,
)
from app.application.services.project_planner.queries.get_plan import GetPlan
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.dependencies.uow.uow_depends import get_uow
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends


def get_plan_service(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> GetPlan:
    return GetPlan(uow, logger)


def get_set_plan_dates(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> SetPlanDatesService:
    return SetPlanDatesService(uow, logger)


def get_add_plan_task(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> AddPlanTaskService:
    return AddPlanTaskService(uow, logger)


def get_update_plan_task(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> UpdatePlanTaskService:
    return UpdatePlanTaskService(uow, logger)


def get_submit_plan_result(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> SubmitPlanResult:
    return SubmitPlanResult(uow, logger)


def get_project_planner_launcher(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> ProjectPlannerLauncher:
    return ProjectPlannerLauncher(uow, logger)
