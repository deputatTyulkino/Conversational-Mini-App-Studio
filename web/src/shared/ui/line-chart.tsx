import {
  CartesianGrid,
  Line,
  LineChart as RechartsLineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type LineChartProps = {
  points: ReadonlyArray<readonly [string | number, number]>;
  xLabel: string;
  yLabel: string;
};

export function LineChart({ points, xLabel, yLabel }: LineChartProps) {
  const title = `${yLabel} по ${xLabel}`;
  if (points.length === 0) {
    return (
      <p className="text-sm text-muted-foreground" role="status">
        Нет данных для графика.
      </p>
    );
  }

  const data = points.map(([x, y]) => ({ x, y }));
  const numericAxis = points.every(([x]) => typeof x === "number");

  return (
    <figure className="min-w-0">
      <figcaption className="mb-2 text-sm font-medium">{title}</figcaption>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <RechartsLineChart data={data} title={title} accessibilityLayer>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis
              dataKey="x"
              name={xLabel}
              type={numericAxis ? "number" : "category"}
              domain={numericAxis ? ["dataMin", "dataMax"] : undefined}
              tick={{ fill: "var(--muted-foreground)", fontSize: 12 }}
            />
            <YAxis tick={{ fill: "var(--muted-foreground)", fontSize: 12 }} />
            <Tooltip
              labelFormatter={(value) => `${xLabel}: ${value}`}
              contentStyle={{
                backgroundColor: "var(--popover)",
                color: "var(--popover-foreground)",
                borderColor: "var(--border)",
              }}
            />
            <Line
              dataKey="y"
              name={yLabel}
              stroke="var(--primary)"
              strokeWidth={2}
              dot={points.length === 1}
              isAnimationActive={false}
            />
          </RechartsLineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
