from uuid import UUID

from app.domain.entities.project_planner.plan import PlanDomain
from app.domain.exceptions.project_planner import PlanNotFoundError
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class BasePlannerService:
    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.uow = uow
        self.logger = logger

    async def get_plan(
        self,
        chat_id: UUID,
        message_id: UUID,
        plan_id: UUID,
        *,
        for_update: bool = False,
    ) -> PlanDomain:
        plan = await self.uow.project_planner.get_plan(plan_id, for_update=for_update)
        if plan is None or plan.chat_id != chat_id or plan.message_id != message_id:
            raise PlanNotFoundError(plan_id=str(plan_id))
        return plan

    async def save_plan(self, plan: PlanDomain) -> None:
        await self.uow.project_planner.update_plan(plan)
        await self.uow.commit()
        self.logger.info(
            f"Updated project plan: plan_id={plan.id}, message_id={plan.message_id}"
        )
