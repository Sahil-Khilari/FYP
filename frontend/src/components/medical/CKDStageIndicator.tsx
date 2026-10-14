import type { CKDStage } from "../../types";
import { cn } from "../../utils/cn";

const STAGES: CKDStage[] = [1, 2, 3, 4, 5];

const STAGE_COLORS: Record<CKDStage, { active: string; ring: string; text: string }> = {
  1: { active: "bg-forest-500", ring: "rgba(47,127,94,0.18)", text: "text-forest-700" },
  2: { active: "bg-forest-400", ring: "rgba(75,157,120,0.18)", text: "text-forest-700" },
  3: { active: "bg-[#c99a1f]", ring: "rgba(201,154,31,0.18)", text: "text-[var(--color-risk-moderate)]" },
  4: { active: "bg-clay-500", ring: "rgba(193,98,45,0.18)", text: "text-clay-700" },
  5: { active: "bg-[#9c3131]", ring: "rgba(156,49,49,0.18)", text: "text-[var(--color-risk-very_high)]" },
};

export function CKDStageIndicator({ stage, compact = false }: { stage: CKDStage; compact?: boolean }) {
  const progressPct = ((stage - 1) / (STAGES.length - 1)) * 100;
  // With 5 equal flex-1 slots, each circle sits at the center of its slot —
  // i.e. inset from the container edge by half a slot width — so the track
  // has to span between those centers, not the full 0-100% container width,
  // or its fill would drift out of alignment with the circles it's supposed
  // to connect (more visibly so the narrower the container).
  const edgeInsetPct = 100 / (2 * STAGES.length);

  return (
    <div>
      <div className="relative flex items-center">
        <div
          className="absolute top-1/2 h-1 -translate-y-1/2 rounded-full bg-ink-200"
          style={{ left: `${edgeInsetPct}%`, right: `${edgeInsetPct}%`, ...(compact ? { top: "16px" } : { top: "22px" }) }}
        />
        <div
          className="absolute top-1/2 h-1 -translate-y-1/2 rounded-full bg-gradient-to-r from-forest-500 via-[#c99a1f] to-clay-500 transition-all duration-700 ease-out"
          style={{
            left: `${edgeInsetPct}%`,
            width: `${(progressPct * (100 - 2 * edgeInsetPct)) / 100}%`,
            ...(compact ? { top: "16px" } : { top: "22px" }),
          }}
        />
        {STAGES.map((s) => (
          <div key={s} className="relative z-10 flex flex-1 flex-col items-center gap-1.5">
            <div
              className={cn(
                "flex items-center justify-center rounded-full font-semibold transition-all duration-300",
                compact ? "h-8 w-8 text-xs" : "h-11 w-11 text-sm",
                s === stage
                  ? cn(STAGE_COLORS[s].active, "text-white scale-110")
                  : s < stage
                    ? cn(STAGE_COLORS[stage].active, "text-white opacity-60")
                    : "bg-white text-ink-400 ring-1 ring-inset ring-ink-300 dark:bg-ink-100",
              )}
              style={s === stage ? { boxShadow: `0 0 0 5px ${STAGE_COLORS[s].ring}` } : undefined}
            >
              {s}
            </div>
            {!compact && (
              <span className={cn("text-[11px] font-medium", s === stage ? STAGE_COLORS[s].text : "text-ink-400")}>
                Stage {s}
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

