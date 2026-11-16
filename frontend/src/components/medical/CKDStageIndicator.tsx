import type { CKDStage } from "../../types";
import { STAGE_GROUPS, stageGroup } from "../../data/clinicalReference";
import { cn } from "../../utils/cn";

const COLORS = [
  { active: "bg-forest-500", ring: "rgba(47,127,94,0.18)", text: "text-forest-700" },
  { active: "bg-[#c99a1f]", ring: "rgba(201,154,31,0.18)", text: "text-[var(--color-risk-moderate)]" },
  { active: "bg-[#9c3131]", ring: "rgba(156,49,49,0.18)", text: "text-[var(--color-risk-very_high)]" },
];

/** The three stages (mild, moderate, severe) with the patient's stage highlighted. */
export function CKDStageIndicator({ stage, compact = false }: { stage: CKDStage; compact?: boolean }) {
  const current = stageGroup(stage).index;
  const progressPct = (current / (STAGE_GROUPS.length - 1)) * 100;
  // Each circle sits at the center of its equal-width slot, so the track spans
  // between the first and last centers rather than the full container width.
  const edgeInsetPct = 100 / (2 * STAGE_GROUPS.length);

  return (
    <div>
      <div className="relative flex items-center">
        <div
          className="absolute top-1/2 h-1 -translate-y-1/2 rounded-full bg-ink-200"
          style={{ left: `${edgeInsetPct}%`, right: `${edgeInsetPct}%`, ...(compact ? { top: "16px" } : { top: "22px" }) }}
        />
        <div
          className="absolute top-1/2 h-1 -translate-y-1/2 rounded-full bg-gradient-to-r from-forest-500 via-[#c99a1f] to-[#9c3131] transition-all duration-700 ease-out"
          style={{
            left: `${edgeInsetPct}%`,
            width: `${(progressPct * (100 - 2 * edgeInsetPct)) / 100}%`,
            ...(compact ? { top: "16px" } : { top: "22px" }),
          }}
        />
        {STAGE_GROUPS.map((g) => (
          <div key={g.name} className="relative z-10 flex flex-1 flex-col items-center gap-1.5">
            <div
              className={cn(
                "flex items-center justify-center rounded-full font-semibold transition-all duration-300",
                compact ? "h-8 w-8 text-[10px]" : "h-11 w-11 text-xs",
                g.index === current
                  ? cn(COLORS[g.index].active, "scale-110 text-white")
                  : g.index < current
                    ? cn(COLORS[g.index].active, "text-white")
                    : "bg-surface-field text-ink-400 ring-1 ring-inset ring-ink-300 dark:bg-ink-100",
              )}
              style={g.index === current ? { boxShadow: `0 0 0 5px ${COLORS[g.index].ring}` } : undefined}
            >
              {g.categories.replace("–G", "–")}
            </div>
            {!compact && (
              <span className={cn("text-center text-[11px] font-medium leading-tight", g.index === current ? COLORS[g.index].text : "text-ink-400")}>
                {g.name}
                <span className="block font-normal text-ink-400">{g.egfrRange}</span>
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
