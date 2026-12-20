import { useState, type FormEvent } from "react";
import type {
  Plan,
  PlanTask,
  PlanChange,
} from "../../../entities/project-planner";
import { dayNumber, isoDay } from "../../../shared/lib";
import { Button, Input, Label } from "../../../shared/ui";

interface Props {
  plan: Plan;
  mode: "dates" | "task";
  task?: PlanTask;
  busy: boolean;
  onSave: (change: PlanChange) => void;
}

export function PlanForm({ plan, mode, task, busy, onSave }: Props) {
  const project = plan.summary.project_interval;
  const previous = plan.tasks.at(-1);
  const today = new Date();
  const localToday = isoDay(
    Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()) / 86400000,
  );
  const initial =
    task?.interval.start ??
    (mode === "task" && previous
      ? isoDay(dayNumber(previous.interval.end) + 1)
      : (project?.start ?? localToday));
  const [start, setStart] = useState(initial);
  const [end, setEnd] = useState(
    task?.interval.end ?? (mode === "dates" ? project?.end : null) ?? initial,
  );
  const [content, setContent] = useState(task?.content ?? "");
  const [ids, setIds] = useState(
    task?.predecessor_ids ?? (previous ? [previous.id] : []),
  );
  const [error, setError] = useState("");
  function submit(event: FormEvent) {
    event.preventDefault();
    const interval = { start, end };
    if (
      !start ||
      !end ||
      start > end ||
      end.length !== 10 ||
      start.length !== 10
    ) {
      setError("Проверьте даты начала и окончания.");
      return;
    }
    if (mode === "dates") {
      onSave({ kind: "dates", interval });
      return;
    }
    if (!content.trim()) {
      setError("Введите содержание задачи.");
      return;
    }
    if (task) {
      const byId = new Map(plan.tasks.map((t) => [t.id, t]));
      const pending = [...ids],
        seen = new Set<string>();
      while (pending.length) {
        const id = pending.pop()!;
        if (id === task.id) {
          setError("Эта зависимость создаёт цикл. Измените предшественников.");
          return;
        }
        if (!seen.has(id)) {
          seen.add(id);
          pending.push(...(byId.get(id)?.predecessor_ids ?? []));
        }
      }
    }
    setError("");
    onSave({
      kind: task ? "edit" : "add",
      task: {
        id: task?.id ?? crypto.randomUUID(),
        content: content.trim(),
        interval,
        predecessor_ids: ids,
      },
    });
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <fieldset disabled={busy} className="grid gap-4">
        {mode === "task" && (
          <Label className="grid gap-2">
            Содержание задачи
            <Input
              required
              value={content}
              onChange={(e) => setContent(e.target.value)}
            />
          </Label>
        )}
        <div className="grid grid-cols-2 gap-3">
          <Label className="grid gap-2">
            Начало
            <Input
              required
              type="date"
              value={start}
              onChange={(e) => setStart(e.target.value)}
            />
          </Label>
          <Label className="grid gap-2">
            Окончание
            <Input
              required
              type="date"
              min={start}
              value={end}
              onChange={(e) => setEnd(e.target.value)}
            />
          </Label>
        </div>
        {mode === "task" && plan.tasks.some((t) => t.id !== task?.id) && (
          <fieldset className="max-h-44 overflow-y-auto">
            <legend className="mb-2 text-sm font-medium">
              Предшественники
            </legend>
            {plan.tasks
              .filter((t) => t.id !== task?.id)
              .map((t) => (
                <label
                  key={t.id}
                  className="flex items-center gap-2 py-1 text-sm"
                >
                  <input
                    type="checkbox"
                    checked={ids.includes(t.id)}
                    onChange={(e) =>
                      setIds(
                        e.target.checked
                          ? [...ids, t.id]
                          : ids.filter((id) => id !== t.id),
                      )
                    }
                  />
                  {t.content}
                </label>
              ))}
          </fieldset>
        )}
        {error && (
          <p role="alert" className="text-sm text-destructive">
            {error}
          </p>
        )}
        <Button type="submit">
          {busy
            ? "Сохраняем…"
            : mode === "dates" && !project
              ? "Создать план"
              : "Сохранить"}
        </Button>
      </fieldset>
    </form>
  );
}
