import { expect, it } from "vitest";
import { previewPlan } from "./preview";
import type { Plan, PlanTask } from "./types";
const interval = { start: "2028-02-28", end: "2028-03-02" };
const empty: Plan = {
  id: "p",
  is_frozen: false,
  tasks: [],
  conflict_count: 0,
  summary: {
    project_interval: interval,
    remaining_days: null,
    latest_task_end: null,
    conflicts: [],
  },
};
const task: PlanTask = {
  id: "first",
  content: "Первая",
  interval: { start: "2028-02-28", end: "2028-02-29" },
  predecessor_ids: [],
};
it("uses inclusive calendar days and keeps parallel tasks independent", () => {
  const plan = previewPlan(empty, { kind: "add", task });
  expect(plan.summary.remaining_days).toBe(2);
  expect(
    previewPlan(plan, { kind: "add", task: { ...task, id: "parallel" } })
      .summary.conflicts,
  ).toEqual([]);
  const next = {
    ...task,
    id: "next",
    predecessor_ids: ["first"],
    interval: { start: "2028-03-01", end: "2028-03-02" },
  };
  const ordered = previewPlan(plan, { kind: "add", task: next });
  expect(ordered.conflict_count).toBe(0);
  const moved = previewPlan(ordered, {
    kind: "edit",
    task: { ...next, interval: { start: "2028-02-27", end: "2028-03-03" } },
  });
  expect(moved.conflict_count).toBe(2);
  expect(moved.summary.remaining_days).toBe(-1);
  expect(ordered.summary.remaining_days).toBe(0);
});
