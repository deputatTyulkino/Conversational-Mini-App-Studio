import { useEffect, useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { chatKeys } from "../../../entities/chat";
import { upsertMessageInCache } from "../../../entities/message";
import {
  dataExplorerApi,
  type DatasetScenario,
  type DatasetRef,
} from "../../../entities/data-explorer";
import {
  DatasetControls,
  useDatasetView,
} from "../../../features/configure-data-explorer";
import { useOpenedDatasetStore } from "../../../features/open-data-explorer";
import {
  Alert,
  AlertDescription,
  Button,
  LineChart,
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "../../../shared/ui";
import { DatasetTable } from "./dataset-table";

const fmt = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 2 });
const selectClass =
  "mt-1 block max-w-full rounded-lg border bg-background px-2 py-1";

function PanelBody({ target }: { target: DatasetRef }) {
  const { data, source, settings, apply, error, isPending } =
    useDatasetView(target);
  const [tab, setTab] = useState("Таблица");
  const [group, setGroup] = useState(target.scenario?.group ?? "");
  const [metric, setMetric] = useState(target.scenario?.metric ?? "");
  const [discount, setDiscount] = useState(target.scenario?.discount ?? 0);
  const client = useQueryClient();
  const submit = useMutation({
    mutationFn: (scenario: DatasetScenario) =>
      dataExplorerApi.submitResult(target, scenario),
    onSuccess: (exchange) => {
      upsertMessageInCache(client, target.chatId, exchange.user_message);
      upsertMessageInCache(client, target.chatId, exchange.assistant_message);
      void client.invalidateQueries({ queryKey: chatKeys.all });
      const store = useOpenedDatasetStore.getState();
      if (store.ref === target) store.close();
    },
  });
  const problem = error ?? data?.error;
  if (!data?.view) {
    if (problem || (data && data.status !== "started"))
      return (
        <Alert variant="destructive">
          <AlertDescription>
            {problem ?? "Таблица недоступна."}
          </AlertDescription>
        </Alert>
      );
    return <p role="status">Загружаем таблицу…</p>;
  }
  const rows = data.view.rows;
  const metricIndex = data.columns.findIndex((c) => c.name === metric);
  const groupIndex = data.columns.findIndex((c) => c.name === group);
  const groups = new Map<string, { count: number; sum: number }>();
  const factor = metric ? 1 - discount / 100 : 1;
  let total = 0;
  for (const row of rows) {
    const key = group ? String(row[groupIndex] ?? "—") : "Все строки";
    const value = row[metricIndex];
    const amount = metric ? (typeof value === "number" ? value : 0) : 1;
    const entry = groups.get(key) ?? { count: 0, sum: 0 };
    entry.count++;
    entry.sum += amount;
    total += amount;
    groups.set(key, entry);
  }
  const scenario = {
    name: `При скидке ${discount}%, ${metric}`,
    kind: "number" as const,
  };
  const columns = group
    ? [
        { name: group, kind: "text" as const },
        { name: "Строк", kind: "number" as const },
        ...(metric
          ? [{ name: `Сумма · ${metric}`, kind: "number" as const }, scenario]
          : []),
      ]
    : [...data.columns, ...(metric ? [scenario] : [])];
  const rounded = (n: number) => Number((n * factor).toFixed(2));
  const displayRows = group
    ? Array.from(groups, ([label, entry]) => [
        label,
        entry.count,
        ...(metric ? [entry.sum, rounded(entry.sum)] : []),
      ])
    : metric
      ? rows.map((row) => {
          const value = row[metricIndex];
          return [...row, typeof value === "number" ? rounded(value) : null];
        })
      : rows;
  return (
    <>
      {problem && (
        <Alert variant="destructive">
          <AlertDescription>{problem}</AlertDescription>
        </Alert>
      )}
      <div
        className="flex flex-wrap gap-1"
        role="group"
        aria-label="Представление данных"
      >
        {["Таблица", "Дашборд", "Инспектор"].map((name) => (
          <Button
            key={name}
            size="sm"
            variant={tab === name ? "secondary" : "ghost"}
            aria-pressed={tab === name}
            onClick={() => setTab(name)}
          >
            {name}
          </Button>
        ))}
      </div>
      <div className="grid grid-cols-3 gap-3 border-b pb-3 tabular-nums">
        <p role="status">
          <span className="block text-xs text-muted-foreground">Выборка</span>
          <strong>{isPending ? "Обновляем…" : `Строк: ${rows.length}`}</strong>
        </p>
        <p>
          <span className="block text-xs text-muted-foreground">
            {metric || "Столбцы"}
          </span>
          <strong>{metric ? fmt.format(total) : data.columns.length}</strong>
        </p>
        <p>
          <span className="block text-xs text-muted-foreground">
            {metric ? `При скидке ${discount}%` : "Фильтры"}
          </span>
          <strong>
            {metric
              ? fmt.format(total * factor)
              : (settings.filters?.length ?? 0)}
          </strong>
        </p>
      </div>
      {tab === "Инспектор" ? (
        <dl className="min-h-0 overflow-auto overscroll-contain rounded-xl border bg-card p-4">
          <dt className="text-muted-foreground">Столбцы CSV</dt>
          {data.columns.map((c) => (
            <dd key={c.name}>
              {c.name} · {c.kind === "number" ? "число" : "текст"}
            </dd>
          ))}
          <dt className="mt-4 text-muted-foreground">Активные фильтры</dt>
          <dd>{settings.filters?.map((f) => f.column).join(", ") || "Нет"}</dd>
        </dl>
      ) : (
        <>
          <div className="max-h-[36%] shrink-0 space-y-3 overflow-auto overscroll-contain rounded-xl border bg-card p-3">
            <div className="flex flex-wrap gap-4">
              <label>
                Группировка
                <select
                  className={selectClass}
                  value={group}
                  onChange={(e) => setGroup(e.target.value)}
                >
                  <option value="">Исходные строки</option>
                  {data.columns.map((c) => (
                    <option key={c.name}>{c.name}</option>
                  ))}
                </select>
              </label>
              <label>
                Показатель
                <select
                  className={selectClass}
                  value={metric}
                  onChange={(e) => setMetric(e.target.value)}
                >
                  <option value="">Количество строк</option>
                  {data.columns
                    .filter((c) => c.kind === "number")
                    .map((c) => (
                      <option key={c.name}>{c.name}</option>
                    ))}
                </select>
              </label>
              {metric && (
                <label>
                  Скидка · {discount}%
                  <input
                    className="block w-full accent-primary"
                    type="range"
                    min="0"
                    max="100"
                    value={discount}
                    onChange={(e) => setDiscount(Number(e.target.value))}
                  />
                </label>
              )}
            </div>
            <details>
              <summary className="cursor-pointer text-muted-foreground">
                Фильтры и оси графика
              </summary>
              <DatasetControls
                data={source ?? data}
                settings={settings}
                onChange={apply}
              />
            </details>
          </div>
          {tab === "Дашборд" || settings.chart ? (
            <div
              className={
                tab === "Дашборд"
                  ? "min-h-0 overflow-auto rounded-xl border bg-card p-3"
                  : "max-h-[22%] overflow-auto rounded-xl border bg-card p-2"
              }
            >
              <LineChart
                points={
                  settings.chart
                    ? data.view.points
                    : Array.from(
                        groups,
                        ([label, value]) =>
                          [label, value.sum * factor] as [string, number],
                      )
                }
                xLabel={settings.chart?.x ?? (group || "Выборка")}
                yLabel={settings.chart?.y ?? (metric || "Количество строк")}
              />
            </div>
          ) : null}
          {tab === "Таблица" && (
            <DatasetTable
              key={JSON.stringify([settings.filters, group, metric])}
              columns={columns}
              rows={displayRows}
            />
          )}
        </>
      )}
      <footer className="-mx-4 -mb-4 mt-auto flex shrink-0 flex-wrap items-center justify-between gap-2 border-t bg-background p-3">
        <p
          className="min-w-0 flex-1 text-sm text-muted-foreground"
          aria-label="Предпросмотр итога"
        >
          {[
            `Строк в выборке: ${rows.length}`,
            metric && `${metric}: ${fmt.format(total)}`,
            metric &&
              discount > 0 &&
              `при скидке ${discount}% — ${fmt.format(total * factor)}`,
            group && `${group}: групп ${groups.size}`,
            ...(settings.filters ?? []).map(
              (f) =>
                `${f.column}: ${"values" in f ? f.values.join(", ") : f.minimum + "–" + f.maximum}`,
            ),
          ]
            .filter(Boolean)
            .join(" · ")}
        </p>
        <Button
          size="sm"
          disabled={isPending || submit.isPending}
          onClick={() =>
            submit.mutate({
              ...settings,
              group: group || null,
              metric: metric || null,
              discount: metric ? discount : 0,
            })
          }
        >
          {submit.isPending ? "Отправляем…" : "Вернуть итог в чат"}
        </Button>
        {submit.isError && (
          <p role="alert" className="w-full text-sm text-destructive">
            Не удалось отправить итог. Попробуйте ещё раз.
          </p>
        )}
      </footer>
    </>
  );
}

export function DataExplorerPanel({ chatId }: { chatId: string }) {
  const target = useOpenedDatasetStore((state) => state.ref);
  const close = useOpenedDatasetStore((state) => state.close);
  const mountedChat = useRef<string | null>(null);
  useEffect(() => {
    mountedChat.current = chatId;
    return () => {
      mountedChat.current = null;
      // StrictMode immediately mounts the same chat again during effect replay.
      queueMicrotask(() => {
        if (
          mountedChat.current !== chatId &&
          useOpenedDatasetStore.getState().ref?.chatId === chatId
        )
          close();
      });
    };
  }, [chatId, close]);
  const open = target?.chatId === chatId;
  return (
    <Sheet
      open={open}
      onOpenChange={(next) => {
        if (!next && open) close();
      }}
    >
      <SheetContent
        side="right"
        className="gap-0 p-0 data-[side=right]:w-full data-[side=right]:sm:w-2/3 data-[side=right]:sm:max-w-none"
      >
        <SheetHeader className="border-b p-4">
          <SheetTitle>Data Explorer</SheetTitle>
          <SheetDescription className="sr-only">
            Просмотр таблицы CSV с фильтрами и графиком
          </SheetDescription>
        </SheetHeader>
        <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden p-4">
          {open && <PanelBody key={target.datasetId} target={target} />}
        </div>
      </SheetContent>
    </Sheet>
  );
}
