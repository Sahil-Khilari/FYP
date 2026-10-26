import type { FeatureImportance, ValueStatus } from "../../types";
import type { Reading } from "../../data/plainLanguage";
import { STATUS_LABEL } from "../../data/plainLanguage";
import { cn } from "../../utils/cn";

const points = (v: number) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v * 100).toFixed(1)}`;

/** "N in 100": a grid of 100 people with the expected number highlighted. */
export function PeopleGrid({ probability, label }: { probability: number; label: string }) {
  const n = Math.round(probability * 100);
  return (
    <div role="img" aria-label={`${n} out of 100 ${label}`} className="grid w-full max-w-[260px] grid-cols-10 gap-1.5">
      {Array.from({ length: 100 }, (_, k) => (
        <span
          key={k}
          className={cn("aspect-square rounded-full transition-colors duration-500", k < n ? "bg-clay-500" : "bg-ink-200")}
          style={{ transitionDelay: `${k * 4}ms` }}
        />
      ))}
    </div>
  );
}

/**
 * SHAP waterfall: from a typical patient's chance, each factor pushes the estimate up or
 * down, ending at this patient's chance. Bars are drawn to scale against the largest push.
 */
export function ShapWaterfall({ factors, typical, final }: { factors: FeatureImportance[]; typical: number; final: number }) {
  const rows = factors
    .filter((f) => f.contribution !== undefined && Math.abs(f.contribution) >= 0.0005)
    .sort((a, b) => Math.abs(b.contribution ?? 0) - Math.abs(a.contribution ?? 0));
  const largest = Math.max(1e-9, ...rows.map((f) => Math.abs(f.contribution ?? 0)));
  return (
    <div className="space-y-1.5">
      <EndRow label="A typical patient" value={typical} />
      {rows.map((f) => {
        const c = f.contribution ?? 0;
        const width = `${(Math.abs(c) / largest) * 50}%`;
        return (
          <div key={f.feature} className="grid grid-cols-[minmax(0,9rem)_1fr_3.5rem] items-center gap-2 text-sm sm:grid-cols-[minmax(0,12rem)_1fr_4rem]">
            <span className="truncate text-ink-700" title={f.feature}>
              {f.feature} <span className="text-xs text-ink-400">({f.value}{f.unit && typeof f.value === "number" ? ` ${f.unit}` : ""})</span>
            </span>
            <div className="relative h-5">
              <div className="absolute inset-y-0 left-1/2 w-px bg-ink-300" />
              <div
                className={cn("absolute inset-y-0.5 rounded", c > 0 ? "left-1/2 bg-clay-500" : "right-1/2 bg-forest-500")}
                style={{ width }}
              />
            </div>
            <span className={cn("text-right font-semibold tabular-nums", c > 0 ? "text-clay-700" : "text-forest-700")}>{points(c)}</span>
          </div>
        );
      })}
      <EndRow label="You" value={final} strong />
      <p className="pt-1 text-xs text-ink-400">
        Numbers are percentage points. Orange bars raise your estimate, green bars lower it; together they add up exactly to the
        difference between a typical patient and you.
      </p>
    </div>
  );
}

function EndRow({ label, value, strong }: { label: string; value: number; strong?: boolean }) {
  return (
    <div className={cn("flex items-center justify-between rounded-lg px-3 py-2 text-sm", strong ? "bg-clay-50 font-semibold text-ink-900" : "bg-ink-50 text-ink-700")}>
      <span>{label}</span>
      <span className="tabular-nums">{(value * 100).toFixed(1)}%</span>
    </div>
  );
}

const STATUS_TONE: Record<ValueStatus, string> = {
  low: "bg-amber-50 text-amber-800 ring-amber-200",
  borderline: "bg-amber-50 text-amber-800 ring-amber-200",
  normal: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  high: "bg-red-50 text-red-700 ring-red-200",
};

export function StatusChip({ status }: { status: ValueStatus }) {
  return (
    <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset", STATUS_TONE[status])}>
      {STATUS_LABEL[status]}
    </span>
  );
}

/** Where a value sits on a scale, with the usual range shaded. */
export function RangeBar({ reading }: { reading: Reading }) {
  const [min, max] = reading.scale;
  const at = (v: number) => `${Math.min(100, Math.max(0, ((v - min) / (max - min)) * 100))}%`;
  const [lo, hi] = reading.normal;
  return (
    <div className="mt-3">
      <div className="relative h-2.5 rounded-full bg-ink-100">
        <div className="absolute inset-y-0 rounded-full bg-emerald-200/80 dark:bg-emerald-700/50" style={{ left: at(lo), width: `calc(${at(hi)} - ${at(lo)})` }} />
        <div
          className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-ink-800 shadow dark:border-ink-50"
          style={{ left: at(reading.value) }}
        />
      </div>
      <div className="mt-1 flex justify-between text-[11px] tabular-nums text-ink-400">
        <span>{min}</span>
        <span>{max}</span>
      </div>
      <p className="text-xs text-ink-500">
        <span className="mr-1.5 inline-block h-2 w-3 rounded-sm bg-emerald-200/80 align-middle dark:bg-emerald-700/50" />
        Usual range: {reading.rangeText}
      </p>
    </div>
  );
}
