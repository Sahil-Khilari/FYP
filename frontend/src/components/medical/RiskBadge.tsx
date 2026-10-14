import type { RiskLevel } from "../../types";
import { RISK_LEVEL_LABEL } from "../../data/clinicalReference";
import { cn } from "../../utils/cn";

const TONES: Record<RiskLevel, string> = {
  low: "bg-[var(--color-risk-low-bg)] text-[var(--color-risk-low)]",
  moderate: "bg-[var(--color-risk-moderate-bg)] text-[var(--color-risk-moderate)]",
  high: "bg-[var(--color-risk-high-bg)] text-[var(--color-risk-high)]",
  very_high: "bg-[var(--color-risk-very_high-bg)] text-[var(--color-risk-very_high)]",
};

export function RiskBadge({ level, className }: { level: RiskLevel; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold", TONES[level], className)}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {RISK_LEVEL_LABEL[level]} Risk
    </span>
  );
}

export function ProvenanceBadge({ provenance }: { provenance: "manual" | "ocr" | "ocr_edited" }) {
  const map = {
    manual: { label: "Manual Entry", tone: "bg-ink-100 text-ink-600" },
    ocr: { label: "OCR Extracted", tone: "bg-forest-50 text-forest-700" },
    ocr_edited: { label: "Manually Edited", tone: "bg-clay-50 text-clay-700" },
  } as const;
  const { label, tone } = map[provenance];
  return <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-medium", tone)}>{label}</span>;
}
