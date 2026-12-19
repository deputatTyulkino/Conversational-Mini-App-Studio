from dataclasses import replace
from datetime import date
from uuid import uuid4

import pytest

from app.domain.entities.project_planner.plan import ConflictKind, PlanDomain
from app.domain.exceptions.project_planner import (
    DependencyCycleError,
    InvalidPlanError,
    PlanTaskNotFoundError,
)
from app.domain.value_objects.date_interval import DateInterval


def days(start: int, end: int) -> DateInterval:
    return DateInterval(date(2028, 3, start), date(2028, 3, end))


@pytest.fixture
def plan():
    return PlanDomain(uuid4(), uuid4(), uuid4()).set_interval(days(2, 10))


def test_initial_form_and_empty_timeline(plan):
    draft = replace(plan, interval=None)
    with pytest.raises(InvalidPlanError):
        draft.add_task("Шаг", days(2, 2))
    assert draft.summarize().project_interval is None
    assert plan.summarize().remaining_days is None
    assert plan.summarize().conflict_count == 0


def test_parallel_tasks_default_dependency_and_float(plan):
    plan = plan.add_task("Слайды", days(2, 5)).add_task("Текст", days(2, 5), ())
    plan = plan.add_task("Репетиция", days(6, 6))
    assert plan.tasks[-1].predecessor_ids == (plan.tasks[1].id,)
    assert plan.summarize().conflict_count == 0
    assert plan.summarize().remaining_days == 4


def test_move_before_both_predecessors_and_resize_outside(plan):
    plan = plan.add_task("А", days(5, 6)).add_task("Б", days(6, 7), ())
    ids = tuple(task.id for task in plan.tasks)
    plan = plan.add_task("В", days(7, 10), ids)
    assert plan.summarize().remaining_days == 0
    assert [c.predecessor_id for c in plan.summarize().conflicts] == [ids[1]]
    last = plan.tasks[-1]
    moved = plan.update_task(replace(last, interval=days(2, 3)))
    assert [c.predecessor_id for c in moved.summarize().conflicts] == list(ids)
    resized = moved.update_task(replace(last, interval=days(1, 12)))
    summary = resized.summarize()
    assert summary.remaining_days == -2
    assert summary.conflict_count == 3
    assert [c.kind for c in summary.conflicts].count(ConflictKind.OUTSIDE_PROJECT) == 1
    assert all(c.task_id == last.id for c in summary.conflicts)


def test_cycle_and_missing_links_preserve_original_plan(plan):
    plan = (
        plan.add_task("А", days(2, 2))
        .add_task("Б", days(3, 3))
        .add_task("В", days(4, 4))
    )
    first, _, last = plan.tasks
    for predecessor in (first.id, last.id):
        with pytest.raises(DependencyCycleError):
            plan.update_task(replace(first, predecessor_ids=(predecessor,)))
    with pytest.raises(PlanTaskNotFoundError):
        plan.add_task("Г", days(5, 5), (uuid4(),))
    with pytest.raises(InvalidPlanError):
        plan.add_task("Г", days(5, 5), (last.id, last.id))
    assert plan.tasks[0].predecessor_ids == ()
    assert plan.summarize().conflicts == ()


def test_calendar_boundaries():
    interval = DateInterval(date(2028, 2, 28), date(2028, 2, 29))
    assert interval.duration_days == 2
    assert interval.finishes_before(days(1, 1))
    assert DateInterval(date.max, date.max).duration_days == 1
    with pytest.raises(InvalidPlanError):
        days(2, 1)
