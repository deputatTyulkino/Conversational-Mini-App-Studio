import { useEffect } from "react";
import type { DatasetRef } from "../../../entities/data-explorer";
import {
  DatasetControls,
  useDatasetView,
} from "../../../features/configure-data-explorer";
import { useOpenedDatasetStore } from "../../../features/open-data-explorer";
import {
  Alert,
  AlertDescription,
  LineChart,
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "../../../shared/ui";
import { DatasetTable } from "./dataset-table";

function PanelBody({ target }: { target: DatasetRef }) {
  const { data, settings, apply, error, isPending } = useDatasetView(target);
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
  return (
    <>
      {problem && (
        <Alert variant="destructive">
          <AlertDescription>{problem}</AlertDescription>
        </Alert>
      )}
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(12rem,15rem)_minmax(0,1fr)]">
        <DatasetControls data={data} settings={settings} onChange={apply} />
        <div className="min-w-0 space-y-5">
          <p role="status" className="text-sm text-muted-foreground">
            {isPending
              ? "Обновляем представление…"
              : `Строк: ${data.view.rows.length}`}
          </p>
          {settings.chart && (
            <LineChart
              points={data.view.points}
              xLabel={settings.chart.x}
              yLabel={settings.chart.y}
            />
          )}
          <DatasetTable
            key={JSON.stringify(settings.filters)}
            columns={data.columns}
            rows={data.view.rows}
          />
        </div>
      </div>
    </>
  );
}

export function DataExplorerPanel({ chatId }: { chatId: string }) {
  const target = useOpenedDatasetStore((state) => state.ref);
  const close = useOpenedDatasetStore((state) => state.close);
  useEffect(
    () => () => {
      if (useOpenedDatasetStore.getState().ref?.chatId === chatId) close();
    },
    [chatId, close],
  );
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
        <div className="min-h-0 flex-1 overflow-y-auto p-4">
          {open && <PanelBody key={target.datasetId} target={target} />}
        </div>
      </SheetContent>
    </Sheet>
  );
}
