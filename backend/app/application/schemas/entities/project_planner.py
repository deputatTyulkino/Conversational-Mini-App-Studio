from uuid import UUID

from app.application.schemas.common import InputSchema, ReadSchema
from app.domain.entities.project_planner.plan import (
    PlanDomain,
    PlanSummary,
    PlanTaskDomain,
)
from app.domain.value_objects.date_interval import DateInterval


class SetPlanDates(InputSchema):
    interval: DateInterval


class AddPlanTask(InputSchema):
    content: str
    interval: DateInterval
    predecessor_ids: tuple[UUID, ...] | None = None


class UpdatePlanTask(InputSchema):
    content: str
    interval: DateInterval
    predecessor_ids: tuple[UUID, ...]


class PlanResultRead(ReadSchema):
    id: UUID
    summary: PlanSummary
    conflict_count: int


class PlanRead(PlanResultRead):
    is_frozen: bool = False
    tasks: tuple[PlanTaskDomain, ...]

    @classmethod
    def from_plan(cls, plan: PlanDomain, *, is_frozen: bool = False) -> "PlanRead":
        summary = plan.summarize()
        return cls(
            id=plan.id,
            tasks=plan.tasks,
            is_frozen=is_frozen,
            summary=summary,
            conflict_count=summary.conflict_count,
        )
