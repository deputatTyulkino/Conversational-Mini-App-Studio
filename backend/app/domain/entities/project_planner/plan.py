from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum
from uuid import UUID, uuid4

from app.domain.entities.project_planner.dependencies import kahn_topological_sort
from app.domain.exceptions.project_planner import (
    InvalidPlanError,
    PlanTaskNotFoundError,
)
from app.domain.value_objects.date_interval import DateInterval


@dataclass(frozen=True)
class PlanTaskDomain:
    id: UUID
    content: str
    interval: DateInterval
    predecessor_ids: tuple[UUID, ...] = ()

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise InvalidPlanError("Укажите содержание задачи")
        if len(set(self.predecessor_ids)) != len(self.predecessor_ids):
            raise InvalidPlanError("Предшественник указан дважды", task_id=str(self.id))


class ConflictKind(StrEnum):
    OUTSIDE_PROJECT = "outside_project"
    DEPENDENCY_ORDER = "dependency_order"


@dataclass(frozen=True)
class ScheduleConflict:
    kind: ConflictKind
    task_id: UUID
    predecessor_id: UUID | None = None


@dataclass(frozen=True)
class PlanSummary:
    project_interval: DateInterval | None
    latest_task_end: date | None
    remaining_days: int | None
    conflicts: tuple[ScheduleConflict, ...]

    @property
    def conflict_count(self) -> int:
        return len(self.conflicts)


@dataclass(frozen=True)
class PlanDomain:
    id: UUID
    chat_id: UUID
    message_id: UUID
    interval: DateInterval | None = None
    tasks: tuple[PlanTaskDomain, ...] = ()

    def __post_init__(self) -> None:
        if self.tasks and self.interval is None:
            raise InvalidPlanError("Сначала задайте даты проекта")
        graph: dict[UUID, list[UUID]] = {task.id: [] for task in self.tasks}
        if len(graph) != len(self.tasks):
            raise InvalidPlanError("Идентификаторы задач должны быть уникальны")
        for task in self.tasks:
            for predecessor in task.predecessor_ids:
                if predecessor not in graph:
                    raise PlanTaskNotFoundError(task_id=str(predecessor))
                graph[predecessor].append(task.id)
        kahn_topological_sort(graph)

    def set_interval(self, interval: DateInterval) -> "PlanDomain":
        return replace(self, interval=interval)

    def add_task(
        self,
        content: str,
        interval: DateInterval,
        predecessor_ids: tuple[UUID, ...] | None = None,
    ) -> "PlanDomain":
        if predecessor_ids is None:
            predecessor_ids = (self.tasks[-1].id,) if self.tasks else ()
        task = PlanTaskDomain(uuid4(), content, interval, predecessor_ids)
        return replace(self, tasks=(*self.tasks, task))

    def update_task(self, task: PlanTaskDomain) -> "PlanDomain":
        if not any(item.id == task.id for item in self.tasks):
            raise PlanTaskNotFoundError(task_id=str(task.id))
        return replace(
            self,
            tasks=tuple(task if item.id == task.id else item for item in self.tasks),
        )

    def summarize(self) -> PlanSummary:
        if not self.tasks or self.interval is None:
            return PlanSummary(self.interval, None, None, ())
        by_id = {task.id: task for task in self.tasks}
        conflicts = []
        for task in self.tasks:
            if not self.interval.contains(task.interval):
                conflicts.append(
                    ScheduleConflict(ConflictKind.OUTSIDE_PROJECT, task.id)
                )
            for predecessor in task.predecessor_ids:
                if not by_id[predecessor].interval.finishes_before(task.interval):
                    conflicts.append(
                        ScheduleConflict(
                            ConflictKind.DEPENDENCY_ORDER, task.id, predecessor
                        )
                    )
        latest = max(task.interval.end for task in self.tasks)
        return PlanSummary(
            self.interval, latest, (self.interval.end - latest).days, tuple(conflicts)
        )
