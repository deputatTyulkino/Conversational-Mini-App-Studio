import type { DatasetRead } from "../../../entities/data-explorer";

export function columnPrecision(data: DatasetRead) {
  return data.columns.map((column, index) => {
    let places = 0;
    if (column.kind !== "number") return places;
    for (const row of data.view?.rows ?? []) {
      const value = row[index];
      if (typeof value !== "number" || Number.isInteger(value)) continue;
      const [mantissa, exponent = "0"] = value.toString().split("e");
      const fraction = mantissa.split(".")[1] ?? "";
      places = Math.max(places, fraction.length - Number(exponent));
    }
    return places;
  });
}
