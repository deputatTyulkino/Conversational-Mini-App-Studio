import { expect, it } from "vitest";
import { columnPrecision } from "./column-precision";

it("keeps integer steps and detects fractional precision between integer bounds", () => {
  expect(
    columnPrecision({
      status: "completed",
      error: null,
      number_bounds: null,
      text_options: null,
      columns: ["Заказы", "Выручка", "Коэффициент"].map((name) => ({
        name,
        kind: "number",
      })),
      view: {
        points: [],
        rows: [
          [3, -2, null],
          [null, -0.25, 1.5e-7],
          [45, 3, 1],
        ],
      },
    }),
  ).toEqual([0, 2, 8]);
});
