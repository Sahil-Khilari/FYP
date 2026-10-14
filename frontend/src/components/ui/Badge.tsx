import type { ReactNode } from "react";
import { cn } from "../../utils/cn";

type Tone = "forest" | "clay" | "ink" | "green" | "amber" | "orange" | "red";

const toneClasses: Record<Tone, string> = {
  forest: "bg-forest-50 text-forest-700 ring-1 ring-inset ring-forest-200",
  clay: "bg-clay-50 text-clay-700 ring-1 ring-inset ring-clay-200",
  ink: "bg-ink-100 text-ink-600 ring-1 ring-inset ring-ink-200",
  green: "bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200",
  amber: "bg-amber-50 text-amber-800 ring-1 ring-inset ring-amber-200",
  orange: "bg-orange-50 text-orange-800 ring-1 ring-inset ring-orange-200",
  red: "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200",
};

export function Badge({ children, tone = "ink", className }: { children: ReactNode; tone?: Tone; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium",
        toneClasses[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}
