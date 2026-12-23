export interface PlanRef {
  chatId: string;
  messageId: string;
  planId: string;
}
export interface Interval {
  start: string;
  end: string;
}
export interface PlanTask {
  id: string;
  content: string;
  interval: Interval;
  predecessor_ids: string[];
}
export interface PlanConflict {
  kind: "outside_project" | "dependency_order";
  task_id: string;
  predecessor_id: string | null;
}
export interface Plan {
  is_frozen: boolean;
  id: string;
  tasks: PlanTask[];
  conflict_count: number;
  summary: {
    project_interval: Interval | null;
    latest_task_end: string | null;
    remaining_days: number | null;
    conflicts: PlanConflict[];
  };
}
export type PlanChange =
  | { kind: "dates"; interval: Interval }
  | { kind: "add" | "edit"; task: PlanTask };
