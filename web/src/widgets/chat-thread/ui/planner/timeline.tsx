import { useRef, useState, type PointerEvent } from "react";
import type {
  Interval,
  Plan,
  PlanTask,
} from "../../../../entities/project-planner";
import { dayNumber, isoDay, formatDay } from "../../../../shared/lib";

type Drag = {
  task: PlanTask;
  mode: "move" | "start" | "end";
  pointer: number;
  origin: number;
  width: number;
  delta: number;
};
function moved({ task, mode, delta }: Drag): Interval {
  const start = dayNumber(task.interval.start),
    end = dayNumber(task.interval.end);
  if (mode === "move") {
    const shift = Math.max(
      dayNumber("0001-01-01") - start,
      Math.min(delta, dayNumber("9999-12-31") - end),
    );
    return { start: isoDay(start + shift), end: isoDay(end + shift) };
  }
  return {
    start: isoDay(mode === "start" ? Math.min(start + delta, end) : start),
    end: isoDay(mode === "end" ? Math.max(end + delta, start) : end),
  };
}
export function Timeline({
  plan,
  busy,
  onEdit,
  onMove,
}: {
  plan: Plan;
  busy: boolean;
  onEdit: (task: PlanTask) => void;
  onMove: (task: PlanTask) => void;
}) {
  const [drag, setDrag] = useState<Drag | null>(null);
  const track = useRef<HTMLDivElement>(null);
  const project = plan.summary.project_interval!;
  let first = dayNumber(project.start),
    last = dayNumber(project.end);
  for (const { interval } of plan.tasks) {
    first = Math.min(first, dayNumber(interval.start));
    last = Math.max(last, dayNumber(interval.end));
  }
  // Leave room to drag a task beyond either project boundary.
  first = Math.max(dayNumber("0001-01-01"), first - 1);
  last = Math.min(dayNumber("9999-12-31"), last + 1);
  const days = last - first + 1;
  const x = (iso: string) => ((dayNumber(iso) - first) / days) * 100;
  function begin(
    event: PointerEvent<HTMLDivElement>,
    task: PlanTask,
    mode: Drag["mode"],
  ) {
    if (busy || !event.isPrimary || event.button !== 0 || !track.current)
      return;
    event.stopPropagation();
    event.currentTarget.setPointerCapture(event.pointerId);
    setDrag({
      task,
      mode,
      pointer: event.pointerId,
      origin: event.clientX,
      width: track.current.getBoundingClientRect().width,
      delta: 0,
    });
  }
  function delta(event: PointerEvent) {
    return drag
      ? Math.round(((event.clientX - drag.origin) * days) / drag.width)
      : 0;
  }
  const shown = plan.tasks.map((task) =>
    drag?.task.id === task.id ? { ...task, interval: moved(drag) } : task,
  );
  const ticks = Array.from(
    { length: Math.min(days, 4) },
    (_, i) => first + Math.round((i * (days - 1)) / (Math.min(days, 4) - 1)),
  );
  return (
    <section
      aria-label="Шкала времени"
      className="rounded-xl border bg-card p-3"
    >
      <div className="grid grid-cols-[32%_1fr] items-end border-b pb-2 text-xs text-muted-foreground">
        <span>Задача</span>
        <div className="flex justify-between gap-1">
          {ticks.map((day) => (
            <span key={day}>
              {isoDay(day).slice(5).split("-").reverse().join(".")}
            </span>
          ))}
        </div>
      </div>
      {!shown.length && (
        <p className="py-8 text-center text-sm text-muted-foreground">
          В плане пока нет задач.
        </p>
      )}
      <div
        className="relative"
        onPointerCancel={() => setDrag(null)}
        onPointerMove={(e) => {
          if (drag?.pointer === e.pointerId)
            setDrag({ ...drag, delta: delta(e) });
        }}
        onPointerUp={(e) => {
          if (!drag || drag.pointer !== e.pointerId) return;
          const interval = moved({ ...drag, delta: delta(e) });
          setDrag(null);
          if (
            interval.start !== drag.task.interval.start ||
            interval.end !== drag.task.interval.end
          )
            onMove({ ...drag.task, interval });
        }}
      >
        {shown.map((task, index) => {
          const conflict = plan.summary.conflicts.some(
            (c) => c.task_id === task.id,
          );
          return (
            <div
              key={task.id}
              className="grid grid-cols-[32%_1fr] items-center border-b py-2 last:border-b-0"
            >
              <div className="min-w-0 pr-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onEdit(task)}
                  className="block max-w-full truncate py-1 text-left text-sm font-medium underline-offset-2 hover:underline"
                >
                  {task.content}
                </button>
                <span className="block text-xs text-muted-foreground">
                  {formatDay(task.interval.start)} —{" "}
                  {formatDay(task.interval.end)}
                </span>
              </div>
              <div
                ref={index === 0 ? track : undefined}
                className="relative h-8 rounded bg-muted/30"
              >
                <div
                  title={task.content}
                  className={`absolute top-0 flex h-full min-w-1 touch-none select-none items-center justify-between rounded cursor-grab before:pointer-events-none before:absolute before:inset-x-0 before:top-3 before:h-2 before:rounded-full ${conflict ? "before:bg-destructive" : "before:bg-foreground/65"}`}
                  style={{
                    left: x(task.interval.start) + "%",
                    width:
                      ((dayNumber(task.interval.end) -
                        dayNumber(task.interval.start) +
                        1) /
                        days) *
                        100 +
                      "%",
                  }}
                  onPointerDown={(e) => begin(e, task, "move")}
                >
                  {(["start", "end"] as const).map((edge) => (
                    <div
                      key={edge}
                      className="h-full w-2 max-w-[25%] cursor-ew-resize relative"
                      onPointerDown={(e) => begin(e, task, edge)}
                    />
                  ))}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
