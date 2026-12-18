import type {
  Cell,
  DatasetRead,
  DatasetViewRequest,
} from "../../../entities/data-explorer";

export function previewView(
  dataset: DatasetRead,
  settings: DatasetViewRequest,
): DatasetRead {
  if (!dataset.view) return dataset;
  const indexes = new Map(
    dataset.columns.map(({ name }, index) => [name, index]),
  );
  const predicates = (settings.filters ?? []).map((filter) => {
    const index = indexes.get(filter.column);
    if ("values" in filter) {
      const values = new Set(filter.values);
      return (row: Cell[]) => {
        const value = index === undefined ? null : row[index];
        return typeof value === "string" && values.has(value);
      };
    }
    return (row: Cell[]) => {
      const value = index === undefined ? null : row[index];
      return (
        typeof value === "number" &&
        value >= filter.minimum &&
        value <= filter.maximum
      );
    };
  });
  const rows = dataset.view.rows.filter((row) =>
    predicates.every((matches) => matches(row)),
  );
  const points: [string | number, number][] = [];
  if (settings.chart) {
    const x = indexes.get(settings.chart.x);
    const y = indexes.get(settings.chart.y);
    if (x !== undefined && y !== undefined) {
      for (const row of rows) {
        const label = row[x],
          value = row[y];
        if (label !== null && typeof value === "number")
          points.push([label, value]);
      }
    }
  }
  return { ...dataset, view: { rows, points } };
}
