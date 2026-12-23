from uuid import UUID

from app.application.schemas.entities.project_planner import PlanRead
from app.application.services.project_planner.common import BasePlannerService


class GetPlan(BasePlannerService):
    async def __call__(
        self, chat_id: UUID, message_id: UUID, plan_id: UUID
    ) -> PlanRead:
        async with self.uow:
            plan = await self.get_plan(chat_id, message_id, plan_id)
            return PlanRead.from_plan(plan, is_frozen=await self.is_frozen(plan))
