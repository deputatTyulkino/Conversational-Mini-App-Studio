from uuid import UUID

from app.application.schemas.entities.project_planner import (
    AddPlanTask,
    PlanRead,
    SetPlanDates,
    UpdatePlanTask,
)
from app.application.services.project_planner.common import BasePlannerService
from app.domain.entities.project_planner.plan import PlanTaskDomain


class SetPlanDatesService(BasePlannerService):
    async def __call__(
        self, chat_id: UUID, message_id: UUID, plan_id: UUID, data: SetPlanDates
    ) -> PlanRead:
        async with self.uow:
            plan = await self.get_plan(chat_id, message_id, plan_id, for_update=True)
            updated = plan.set_interval(data.interval)
            await self.save_plan(updated)
        return PlanRead.from_plan(updated)


class AddPlanTaskService(BasePlannerService):
    async def __call__(
        self, chat_id: UUID, message_id: UUID, plan_id: UUID, data: AddPlanTask
    ) -> PlanRead:
        async with self.uow:
            plan = await self.get_plan(chat_id, message_id, plan_id, for_update=True)
            updated = plan.add_task(data.content, data.interval, data.predecessor_ids)
            await self.save_plan(updated)
        return PlanRead.from_plan(updated)


class UpdatePlanTaskService(BasePlannerService):
    async def __call__(
        self,
        chat_id: UUID,
        message_id: UUID,
        plan_id: UUID,
        task_id: UUID,
        data: UpdatePlanTask,
    ) -> PlanRead:
        async with self.uow:
            plan = await self.get_plan(chat_id, message_id, plan_id, for_update=True)
            updated = plan.update_task(
                PlanTaskDomain(
                    task_id, data.content, data.interval, data.predecessor_ids
                )
            )
            await self.save_plan(updated)
        return PlanRead.from_plan(updated)
