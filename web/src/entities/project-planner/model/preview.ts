import { dayNumber } from "../../../shared/lib";
import type { Plan, PlanChange, PlanConflict } from "./types";

export function previewPlan(plan: Plan, change: PlanChange): Plan {
  const interval =
    change.kind === "dates" ? change.interval : plan.summary.project_interval;
  const tasks =
    change.kind === "dates"
      ? plan.tasks
      : change.kind === "add"
        ? [...plan.tasks, change.task]
        : plan.tasks.map((task) =>
            task.id === change.task.id ? change.task : task,
          );
  const byId = new Map(tasks.map((task) => [task.id, task]));
  const conflicts: PlanConflict[] = [];
  let latest: string | null = null;
  for (const task of tasks) {
    if (!latest || latest < task.interval.end) latest = task.interval.end;
    if (
      interval &&
      (task.interval.start < interval.start || task.interval.end > interval.end)
    )
      conflicts.push({
        kind: "outside_project",
        task_id: task.id,
        predecessor_id: null,
      });
    for (const id of task.predecessor_ids) {
      const predecessor = byId.get(id);
      if (predecessor && predecessor.interval.end >= task.interval.start)
        conflicts.push({
          kind: "dependency_order",
          task_id: task.id,
          predecessor_id: id,
        });
    }
  }
  return {
    ...plan,
    tasks,
    conflict_count: conflicts.length,
    summary: {
      project_interval: interval,
      latest_task_end: latest,
      remaining_days:
        latest && interval ? dayNumber(interval.end) - dayNumber(latest) : null,
      conflicts,
    },
  };
}
