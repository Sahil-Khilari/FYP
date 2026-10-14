import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { FeatureImportance } from "../../types";

const DIRECTION_COLOR: Record<string, string> = {
  increases_risk: "var(--color-clay-500)",
  decreases_risk: "var(--color-forest-500)",
  neutral: "var(--color-ink-400)",
};

export function FeatureImportanceChart({ data }: { data: FeatureImportance[] }) {
  const chartData = [...data]
    .sort((a, b) => b.importance - a.importance)
    .map((d) => ({ ...d, importancePct: Math.round(d.importance * 100) }));

  return (
    <div style={{ width: "100%", height: Math.max(180, chartData.length * 52) }}>
      <ResponsiveContainer>
        <BarChart data={chartData} layout="vertical" margin={{ left: 8, right: 24, top: 4, bottom: 4 }} barCategoryGap={14}>
          <XAxis
            type="number"
            domain={[0, 100]}
            tickFormatter={(v) => `${v}%`}
            tick={{ fontSize: 11, fill: "var(--color-ink-400)" }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            type="category"
            dataKey="feature"
            width={120}
            tick={{ fontSize: 12, fill: "var(--color-ink-700)" }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            cursor={{ fill: "rgba(168,155,128,0.12)" }}
            formatter={(value, _name, item) => [`${value}% impact`, item.payload.value !== undefined ? `Value: ${item.payload.value}${item.payload.unit ? " " + item.payload.unit : ""}` : ""]}
            contentStyle={{
              borderRadius: 10,
              border: "1px solid var(--color-ink-200)",
              backgroundColor: "var(--color-surface-raised)",
              color: "var(--color-ink-800)",
              fontSize: 12,
            }}
          />
          <Bar dataKey="importancePct" radius={[0, 6, 6, 0]} maxBarSize={18} animationDuration={700} animationEasing="ease-out">
            {chartData.map((entry) => (
              <Cell key={entry.feature} fill={DIRECTION_COLOR[entry.direction ?? "neutral"]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
