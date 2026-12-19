from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.project_planner.plan import PlanDomain


class IProjectPlannerRepo(ABC):
    @abstractmethod
    async def add_plan(self, plan: PlanDomain) -> None: ...

    @abstractmethod
    async def get_plan(
        self, plan_id: UUID, *, for_update: bool = False
    ) -> PlanDomain | None: ...

    @abstractmethod
    async def update_plan(self, plan: PlanDomain) -> None: ...
