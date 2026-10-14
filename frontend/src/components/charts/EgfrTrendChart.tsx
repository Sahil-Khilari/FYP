import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Assessment } from "../../types";
import { formatDate } from "../../utils/format";

export function EgfrTrendChart({ assessments }: { assessments: Assessment[] }) {
  const data = [...assessments]
    .sort((a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime())
    .map((a) => ({
      date: formatDate(a.created_at),
      egfr: a.prediction.egfr ?? null,
      stage: a.prediction.stage,
    }));

  return (
    <div style={{ width: "100%", height: 240 }}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 8, right: 16, left: -12, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--color-ink-100)" vertical={false} />
          <XAxis dataKey="date" tick={{ fontSize: 11, fill: "var(--color-ink-400)" }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fontSize: 11, fill: "var(--color-ink-400)" }} axisLine={false} tickLine={false} width={36} />
          <Tooltip
            formatter={(value) => [`${value} mL/min/1.73m²`, "eGFR"]}
            contentStyle={{
              borderRadius: 10,
              border: "1px solid var(--color-ink-200)",
              backgroundColor: "var(--color-surface-raised)",
              color: "var(--color-ink-800)",
              fontSize: 12,
            }}
          />
          <Line
            type="monotone"
            dataKey="egfr"
            stroke="var(--color-forest-600)"
            strokeWidth={2.5}
            dot={{ r: 4, fill: "var(--color-forest-600)" }}
            activeDot={{ r: 6 }}
            animationDuration={900}
            animationEasing="ease-out"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
