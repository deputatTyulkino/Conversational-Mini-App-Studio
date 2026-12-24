import { useMemo } from "react";
import { columnPrecision } from "../model/column-precision";
import type {
  DatasetFilter,
  DatasetRead,
  DatasetViewRequest,
} from "../../../entities/data-explorer";
import {
  Button,
  Input,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../../../shared/ui";

interface Props {
  data: DatasetRead;
  settings: DatasetViewRequest;
  onChange: (settings: DatasetViewRequest) => void;
}

export function DatasetControls({ data, settings, onChange }: Props) {
  const filters = settings.filters ?? [];
  const precision = useMemo(() => columnPrecision(data), [data]);
  const numeric = data.columns.filter((column) => column.kind === "number");
  function setFilter(column: string, filter?: DatasetFilter) {
    const next = filters.filter((item) => item.column !== column);
    if (filter) next.push(filter);
    onChange({ ...settings, filters: next });
  }

  return (
    <div className="space-y-4">
      <fieldset className="grid gap-3">
        <legend className="font-medium">Фильтры</legend>
        {data.columns.map(({ name, kind }, index) => {
          const filter = filters.find((item) => item.column === name);
          if (kind === "text") {
            const options = data.text_options?.[name] ?? [];
            if (!options.length) return null;
            const selected = filter && "values" in filter ? filter.values : [];
            return (
              <div key={name} className="grid gap-1 text-sm">
                <span>{name}</span>
                <Select<string | null, true>
                  multiple
                  value={selected.length ? selected : [null]}
                  onValueChange={(next) => {
                    const values = next.filter(
                      (item): item is string => item !== null,
                    );
                    const cleared = selected.length > 0 && next.includes(null);
                    setFilter(
                      name,
                      !cleared && values.length
                        ? { column: name, values }
                        : undefined,
                    );
                  }}
                >
                  <SelectTrigger aria-label={name} className="w-full">
                    <SelectValue>{selected.join(", ") || "—"}</SelectValue>
                  </SelectTrigger>
                  <SelectContent align="start" alignItemWithTrigger={false}>
                    <SelectItem value={null}>—</SelectItem>
                    {options.map((value) => (
                      <SelectItem key={value} value={value}>
                        {value}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            );
          }
          const bounds = data.number_bounds?.[name];
          if (!bounds) return null;
          const places = precision[index];
          const step = places ? `1e-${places}` : 1;
          const snap = (value: number) =>
            places <= 100 ? Number(value.toFixed(places)) : value;
          const format = (value: number) => String(value).replace(".", ",");
          const { minimum, maximum } =
            filter && "minimum" in filter
              ? filter
              : { minimum: bounds[0], maximum: bounds[1] };
          return (
            <fieldset key={name} className="grid gap-1 text-sm">
              <legend>{name}</legend>
              <label>
                От {format(minimum)}
                <Input
                  type="range"
                  min={bounds[0]}
                  max={bounds[1]}
                  step={step}
                  value={minimum}
                  onChange={(event) =>
                    setFilter(name, {
                      column: name,
                      minimum: Math.min(
                        snap(event.currentTarget.valueAsNumber),
                        maximum,
                      ),
                      maximum,
                    })
                  }
                />
              </label>
              <label>
                До {format(maximum)}
                <Input
                  type="range"
                  min={bounds[0]}
                  max={bounds[1]}
                  step={step}
                  value={maximum}
                  onChange={(event) =>
                    setFilter(name, {
                      column: name,
                      minimum,
                      maximum: Math.max(
                        snap(event.currentTarget.valueAsNumber),
                        minimum,
                      ),
                    })
                  }
                />
              </label>
            </fieldset>
          );
        })}
        <Button
          size="sm"
          variant="outline"
          disabled={!filters.length}
          onClick={() => onChange({ ...settings, filters: [] })}
        >
          Сбросить фильтры
        </Button>
      </fieldset>
      {numeric.length > 0 && (
        <fieldset className="flex flex-wrap gap-3">
          <legend className="font-medium">Оси графика</legend>
          {(["x", "y"] as const).map((axis) => (
            <label key={axis} className="grid gap-1 text-sm">
              Ось {axis.toUpperCase()}
              <select
                className="rounded border bg-background p-1"
                value={settings.chart?.[axis] ?? ""}
                onChange={(event) => {
                  const value = event.currentTarget.value;
                  onChange({
                    ...settings,
                    chart: value
                      ? {
                          x: settings.chart?.x ?? data.columns[0].name,
                          y: settings.chart?.y ?? numeric[0].name,
                          [axis]: value,
                        }
                      : null,
                  });
                }}
              >
                <option value="">Не выбрана</option>
                {(axis === "x" ? data.columns : numeric).map(({ name }) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
          ))}
        </fieldset>
      )}
    </div>
  );
}
