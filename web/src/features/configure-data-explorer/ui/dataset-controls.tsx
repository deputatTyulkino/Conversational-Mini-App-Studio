import type {
  DatasetFilter,
  DatasetRead,
  DatasetViewRequest,
} from "../../../entities/data-explorer";
import { Button, Input } from "../../../shared/ui";

interface Props {
  data: DatasetRead;
  settings: DatasetViewRequest;
  onChange: (settings: DatasetViewRequest) => void;
}

export function DatasetControls({ data, settings, onChange }: Props) {
  const filters = settings.filters ?? [];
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
        {data.columns.map(({ name, kind }) => {
          const filter = filters.find((item) => item.column === name);
          if (kind === "text") {
            const options = data.text_options?.[name] ?? [];
            if (!options.length) return null;
            return (
              <label key={name} className="grid gap-1 text-sm">
                {name}
                <select
                  multiple
                  className="rounded border bg-background p-1"
                  value={filter && "values" in filter ? filter.values : []}
                  onChange={(event) => {
                    const values = Array.from(
                      event.currentTarget.selectedOptions,
                      (option) => option.value,
                    );
                    setFilter(
                      name,
                      values.length ? { column: name, values } : undefined,
                    );
                  }}
                >
                  {options.map((value) => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </label>
            );
          }
          const bounds = data.number_bounds?.[name];
          if (!bounds) return null;
          const { minimum, maximum } =
            filter && "minimum" in filter
              ? filter
              : { minimum: bounds[0], maximum: bounds[1] };
          return (
            <fieldset key={name} className="grid gap-1 text-sm">
              <legend>{name}</legend>
              <label>
                От {minimum}
                <Input
                  type="range"
                  min={bounds[0]}
                  max={bounds[1]}
                  step="any"
                  value={minimum}
                  onChange={(event) =>
                    setFilter(name, {
                      column: name,
                      minimum: Math.min(
                        event.currentTarget.valueAsNumber,
                        maximum,
                      ),
                      maximum,
                    })
                  }
                />
              </label>
              <label>
                До {maximum}
                <Input
                  type="range"
                  min={bounds[0]}
                  max={bounds[1]}
                  step="any"
                  value={maximum}
                  onChange={(event) =>
                    setFilter(name, {
                      column: name,
                      minimum,
                      maximum: Math.max(
                        event.currentTarget.valueAsNumber,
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
