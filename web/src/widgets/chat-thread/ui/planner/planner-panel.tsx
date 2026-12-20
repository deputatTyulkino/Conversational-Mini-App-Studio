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
  const [editor, setEditor] = useState<{
    mode: "dates" | "task";
    task?: PlanTask;
  } | null>(null);
  if (!query.data) {
    return query.isError ? (
      <div role="alert">
        Не удалось загрузить план.{" "}
        <Button variant="outline" onClick={() => void query.refetch()}>
          Повторить
        </Button>
      </div>
    ) : (
      <p role="status">Загружаем план…</p>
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
  if (!interval)
    return (
      <section className="mx-auto max-w-md space-y-4">
        <h3 className="font-medium">Даты проекта</h3>
        {alert}
        <PlanForm
          mode="dates"
          plan={plan}
          busy={actions.busy}
          onSave={(change) => actions.save(change)}
        />
      </section>
    );
  const names = new Map(plan.tasks.map((t) => [t.id, t.content]));
  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-medium">
            {formatDay(interval.start)} — {formatDay(interval.end)}
          </h3>
          <p role="status" className="text-sm text-muted-foreground">
            {days === null
              ? "Задачи ещё не добавлены"
              : days < 0
                ? `Опоздание в днях: ${-days}`
                : `Запас в днях: ${days}`}{" "}
            · Конфликтов: {plan.conflict_count}
          </p>
        </div>
        <Button
          size="sm"
          variant="outline"
          disabled={actions.busy}
          onClick={() => setEditor({ mode: "dates" })}
        >
          Изменить даты
        </Button>
      </header>
      <Button
        disabled={actions.busy}
        onClick={() => setEditor({ mode: "task" })}
      >
        Добавить задачу
      </Button>
      {!editor && alert}
      <Timeline
        plan={plan}
        busy={actions.busy}
        onEdit={(task) => setEditor({ mode: "task", task })}
        onMove={(task) => actions.save({ kind: "edit", task })}
      />
      {conflicts.length > 0 && (
        <section aria-label="Конфликты">
          <h3 className="font-medium">Конфликты расписания</h3>
          <ul className="list-inside list-disc text-sm">
            {conflicts.map((c) => (
              <li key={c.task_id + ":" + c.predecessor_id}>
                {names.get(c.task_id)} —{" "}
                {c.kind === "outside_project"
                  ? "за границами проекта"
                  : `начало до завершения задачи «${names.get(c.predecessor_id!)}»`}
              </li>
            ))}
          </ul>
        </section>
      )}
      <Button
        disabled={actions.busy}
        onClick={() => actions.submit(plan, { onSuccess: onClose })}
      >
        Вернуть итог в чат
      </Button>
      <Dialog
        open={editor !== null}
        onOpenChange={(open) => {
          if (!open) setEditor(null);
        }}
      >
        <DialogContent className="max-h-[90dvh] overflow-y-auto">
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
              busy={actions.busy}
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
        <div className="min-h-0 flex-1 overflow-y-auto p-4">
          {target && (
            <PlanBody key={target.planId} target={target} onClose={onClose} />
          )}
        </div>
      </SheetContent>
    </Sheet>
  );
}
