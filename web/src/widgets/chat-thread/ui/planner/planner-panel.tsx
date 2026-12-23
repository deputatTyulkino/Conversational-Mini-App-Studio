import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  planQuery,
  type PlanRef,
  type PlanTask,
} from "../../../../entities/project-planner";
import {
  PlanForm,
  usePlannerActions,
} from "../../../../features/manage-planner";
import {
  Button,
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from "../../../../shared/ui";
import { formatDay } from "../../../../shared/lib";
import { Timeline } from "./timeline";

function PlanBody({
  target,
  onClose,
}: {
  target: PlanRef;
  onClose: () => void;
}) {
  const query = useQuery(planQuery(target));
  const actions = usePlannerActions(target);
  const [view, setView] = useState("График");
  const [editor, setEditor] = useState<{
    mode: "dates" | "task";
    task?: PlanTask;
  } | null>(null);
  if (!query.data) {
    return query.isError ? (
      <div role="alert" className="p-4">
        Не удалось загрузить план.{" "}
        <Button variant="outline" onClick={() => void query.refetch()}>
          Повторить
        </Button>
      </div>
    ) : (
      <p role="status" className="p-4">
        Загружаем план…
      </p>
    );
  }
  const plan = query.data,
    {
      project_interval: interval,
      remaining_days: days,
      conflicts,
    } = plan.summary;
  const alert = actions.error && (
    <p role="alert" className="text-sm text-destructive">
      {actions.error}
    </p>
  );
  const names = new Map(plan.tasks.map((t) => [t.id, t.content]));
  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1 space-y-4 overflow-auto overscroll-contain p-4">
        {!editor && alert}
        {!interval ? (
          <section className="rounded-xl border bg-card p-4">
            <h3 className="mb-1 font-medium">Даты проекта</h3>
            <p className="mb-4 text-sm text-muted-foreground">
              Укажите начало и окончание проекта, чтобы разместить задачи на
              графике.
            </p>
            <Button onClick={() => setEditor({ mode: "dates" })}>
              Установить даты
            </Button>
          </section>
        ) : (
          <>
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted-foreground">
              <span>
                {formatDay(interval.start)} — {formatDay(interval.end)} · Задач:{" "}
                {plan.tasks.length}
              </span>
              {plan.is_frozen ? (
                <span>Только чтение</span>
              ) : (
                <Button
                  size="sm"
                  variant="outline"
                  disabled={actions.busy || plan.is_frozen}
                  onClick={() => setEditor({ mode: "dates" })}
                >
                  Изменить даты
                </Button>
              )}
            </div>
            <div
              role="group"
              aria-label="Представление плана"
              className="flex flex-wrap gap-1"
            >
              {["График", "Зависимости", "Инспектор"].map((item) => (
                <Button
                  key={item}
                  size="sm"
                  aria-pressed={item === view}
                  variant={item === view ? "secondary" : "ghost"}
                  onClick={() => setView(item)}
                >
                  {item}
                </Button>
              ))}
            </div>
            <dl className="grid grid-cols-3 gap-3 border-b pb-3 tabular-nums">
              <div>
                <dt className="text-xs text-muted-foreground">Финиш задач</dt>
                <dd className="font-semibold">
                  {plan.summary.latest_task_end
                    ? formatDay(plan.summary.latest_task_end)
                    : "—"}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">Конфликтов</dt>
                <dd
                  className={
                    plan.conflict_count
                      ? "font-semibold text-destructive"
                      : "font-semibold"
                  }
                >
                  {plan.conflict_count}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">
                  {days !== null && days < 0 ? "Опоздание" : "Запас"}
                </dt>
                <dd className="font-semibold">
                  {days === null ? "—" : Math.abs(days) + " дн."}
                </dd>
              </div>
            </dl>
            {view === "График" && (
              <Timeline
                plan={plan}
                busy={actions.busy || plan.is_frozen}
                onEdit={(task) => setEditor({ mode: "task", task })}
                onMove={(task) => actions.save({ kind: "edit", task })}
              />
            )}
            {view === "Зависимости" && (
              <section className="divide-y rounded-xl border bg-card px-3">
                {plan.tasks.length === 0 && (
                  <p className="py-3 text-muted-foreground">
                    В плане пока нет задач.
                  </p>
                )}
                {plan.tasks.map((task) => (
                  <button
                    key={task.id}
                    disabled={actions.busy || plan.is_frozen}
                    className="grid w-full gap-1 py-3 text-left hover:bg-muted"
                    onClick={() => setEditor({ mode: "task", task })}
                  >
                    <span className="font-medium">{task.content}</span>
                    <span className="text-xs text-muted-foreground">
                      {task.predecessor_ids.length
                        ? "После: " +
                          task.predecessor_ids
                            .map((id) => names.get(id))
                            .join(", ")
                        : "Без предшественников"}
                    </span>
                  </button>
                ))}
              </section>
            )}
            {view === "Инспектор" && (
              <dl className="grid gap-1 rounded-xl border bg-card p-4">
                <dt className="text-xs text-muted-foreground">
                  Период проекта
                </dt>
                <dd>
                  {formatDay(interval.start)} — {formatDay(interval.end)}
                </dd>
                <dt className="mt-2 text-xs text-muted-foreground">
                  Связей между задачами
                </dt>
                <dd>
                  {plan.tasks.reduce(
                    (sum, t) => sum + t.predecessor_ids.length,
                    0,
                  )}
                </dd>
              </dl>
            )}
            {conflicts.length > 0 && (
              <section className="rounded-xl border bg-card p-3">
                <h3 className="mb-2 font-medium">Конфликты расписания</h3>
                <ul className="space-y-2">
                  {conflicts.map((c) => (
                    <li key={c.task_id + ":" + c.predecessor_id}>
                      <button
                        className="text-left hover:underline"
                        disabled={actions.busy || plan.is_frozen}
                        onClick={() =>
                          setEditor({
                            mode: "task",
                            task: plan.tasks.find((t) => t.id === c.task_id),
                          })
                        }
                      >
                        {names.get(c.task_id)} —{" "}
                        {c.kind === "outside_project"
                          ? "за границами проекта"
                          : `начало до завершения задачи «${names.get(c.predecessor_id!)}»`}
                      </button>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </>
        )}
      </div>
      {interval && !plan.is_frozen && (
        <footer className="flex shrink-0 flex-wrap justify-between gap-2 border-t bg-background p-3">
          <Button
            size="sm"
            variant="outline"
            disabled={actions.busy || plan.is_frozen}
            onClick={() => setEditor({ mode: "task" })}
          >
            Добавить задачу
          </Button>
          <Button
            size="sm"
            disabled={actions.busy || plan.is_frozen}
            onClick={() => actions.submit(plan, { onSuccess: onClose })}
          >
            Вернуть в чат
          </Button>
        </footer>
      )}
      <Dialog
        open={editor !== null && !plan.is_frozen}
        onOpenChange={(open) => {
          if (!open) setEditor(null);
        }}
      >
        <DialogContent forceBackdrop className="max-h-[90dvh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>
              {editor?.mode === "dates"
                ? "Даты проекта"
                : editor?.task
                  ? "Изменить задачу"
                  : "Новая задача"}
            </DialogTitle>
          </DialogHeader>
          {alert}
          {editor && (
            <PlanForm
              plan={plan}
              mode={editor.mode}
              task={editor.task}
              busy={actions.busy || plan.is_frozen}
              onSave={(change) =>
                actions.save(change, { onSuccess: () => setEditor(null) })
              }
            />
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
export function PlannerPanel({
  target,
  onClose,
}: {
  target: PlanRef | null;
  onClose: () => void;
}) {
  return (
    <Sheet
      open={!!target}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
    >
      <SheetContent
        side="right"
        className="gap-0 p-0 data-[side=right]:w-full data-[side=right]:sm:w-2/3 data-[side=right]:sm:max-w-none"
      >
        <SheetHeader className="border-b p-4">
          <SheetTitle>Project Planner</SheetTitle>
          <SheetDescription className="sr-only">
            Календарный план проекта и зависимости задач
          </SheetDescription>
        </SheetHeader>
        <div className="min-h-0 flex-1 overflow-hidden">
          {target && (
            <PlanBody key={target.planId} target={target} onClose={onClose} />
          )}
        </div>
      </SheetContent>
    </Sheet>
  );
}
