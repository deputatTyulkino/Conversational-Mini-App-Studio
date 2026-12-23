from uuid import UUID

from app.domain.entities.project_planner.plan import PlanDomain
from app.domain.exceptions.project_planner import PlanFrozenError, PlanNotFoundError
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

    async def is_frozen(self, plan: PlanDomain) -> bool:
        inspect = await self.uow.inspect.get_by_message(plan.message_id)
        return bool(
            inspect
            and inspect.instance_id == plan.id
            and "submitted" in (inspect.result or {})
        )

    async def get_editable_plan(
        self, chat_id: UUID, message_id: UUID, plan_id: UUID
    ) -> PlanDomain:
        plan = await self.get_plan(chat_id, message_id, plan_id, for_update=True)
        if await self.is_frozen(plan):
            raise PlanFrozenError(plan_id=str(plan_id))
        return plan

    async def save_plan(self, plan: PlanDomain) -> None:
        await self.uow.project_planner.update_plan(plan)
        await self.uow.commit()
        self.logger.info(
            f"Updated project plan: plan_id={plan.id}, message_id={plan.message_id}"
        )
