import { Link, Navigate, useParams } from "react-router-dom";
import { ArrowDown, ArrowLeft, ArrowUp, FileEdit, FileScan, Minus } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { RiskBadge } from "../../components/medical/RiskBadge";
import { CKDStageIndicator } from "../../components/medical/CKDStageIndicator";
import { useAssessments } from "../../data/assessmentStore";
import { paths } from "../../routes/paths";
import { formatDate } from "../../utils/format";
import type { Assessment } from "../../types";
import { cn } from "../../utils/cn";

// A lower value is the "better" direction for these metrics; everything
// else (eGFR, confidence) is better when higher.
const LOWER_IS_BETTER = new Set(["Stage", "Creatinine", "1-Year Risk"]);

export function ComparePage() {
  const { idA, idB } = useParams<{ idA: string; idB: string }>();
  const all = useAssessments();
  const a = all.find((x) => x.assessment_id === idA);
  const b = all.find((x) => x.assessment_id === idB);

  if (!a || !b) return <Navigate to={paths.history} replace />;

  // Always show the earlier assessment first (left) so deltas read as A -> B over time.
  const [earlier, later] = new Date(a.created_at) <= new Date(b.created_at) ? [a, b] : [b, a];

  const rows: { label: string; unit?: string; a: number | undefined; b: number | undefined }[] = [
    { label: "Stage", a: earlier.prediction.stage, b: later.prediction.stage },
    { label: "eGFR", unit: "mL/min", a: earlier.prediction.egfr, b: later.prediction.egfr },
    { label: "Creatinine", unit: "mg/dL", a: earlier.prediction.creatinine, b: later.prediction.creatinine },
    {
      label: "1-Year Risk",
      unit: "%",
      a: earlier.prediction.risk ? Number((earlier.prediction.risk.probability * 100).toFixed(1)) : undefined,
      b: later.prediction.risk ? Number((later.prediction.risk.probability * 100).toFixed(1)) : undefined,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="rise-in">
        <Link to={paths.history} className="mb-2 inline-flex items-center gap-1.5 text-sm font-medium text-ink-500 hover:text-ink-800">
          <ArrowLeft className="h-4 w-4" /> Back to History
        </Link>
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Assessment History</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Compare Assessments</h1>
        <p className="mt-1 text-sm text-ink-500">Side-by-side view of what changed between these two assessments.</p>
      </div>

      <div className="stagger grid gap-6 sm:grid-cols-2">
        <AssessmentSummaryCard assessment={earlier} label="Earlier" />
        <AssessmentSummaryCard assessment={later} label="Later" />
      </div>

      <Card padded={false} className="rise-in">
        <div className="border-b border-ink-100 px-5 py-4 sm:px-6">
          <CardHeader title="What Changed" subtitle="Earlier assessment on the left, later assessment on the right." />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-left text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-xs font-semibold uppercase tracking-wide text-ink-400">
                <th className="px-5 py-3 sm:px-6">Metric</th>
                <th className="px-3 py-3">{formatDate(earlier.created_at)}</th>
                <th className="px-3 py-3">{formatDate(later.created_at)}</th>
                <th className="px-3 py-3">Change</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ink-100">
              {rows.map((row) => (
                <tr key={row.label}>
                  <td className="px-5 py-3.5 font-medium text-ink-700 sm:px-6">{row.label}</td>
                  <td className="px-3 py-3.5 text-ink-600">
                    {row.a !== undefined ? `${row.a}${row.unit ? ` ${row.unit}` : ""}` : "--"}
                  </td>
                  <td className="px-3 py-3.5 text-ink-600">
                    {row.b !== undefined ? `${row.b}${row.unit ? ` ${row.unit}` : ""}` : "--"}
                  </td>
                  <td className="px-3 py-3.5">
                    <DeltaBadge label={row.label} a={row.a} b={row.b} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

function AssessmentSummaryCard({ assessment, label }: { assessment: Assessment; label: string }) {
  const { prediction } = assessment;
  return (
    <Card className="hover-lift">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-ink-400">{label}</p>
          <p className="mt-0.5 text-sm text-ink-500">{formatDate(assessment.created_at)}</p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-ink-100 px-2.5 py-1 text-xs font-medium text-ink-600">
          {assessment.input_source === "manual" ? <FileEdit className="h-3.5 w-3.5" /> : <FileScan className="h-3.5 w-3.5" />}
          {assessment.input_source === "manual" ? "Manual" : "OCR"}
        </span>
      </div>
      <div className="mt-4">
        <CKDStageIndicator stage={prediction.stage} compact />
      </div>
      <div className="mt-4 flex items-center justify-between">
        <p className="font-display text-lg font-semibold text-ink-900">Stage {prediction.stage}</p>
        {prediction.risk_level && <RiskBadge level={prediction.risk_level} />}
      </div>
    </Card>
  );
}

function DeltaBadge({ label, a, b }: { label: string; a?: number; b?: number }) {
  if (a === undefined || b === undefined) return <span className="text-ink-400">--</span>;
  const diff = Number((b - a).toFixed(1));
  if (diff === 0) {
    return (
      <span className="inline-flex items-center gap-1 text-xs font-medium text-ink-500">
        <Minus className="h-3.5 w-3.5" /> No change
      </span>
    );
  }

  const lowerIsBetter = LOWER_IS_BETTER.has(label);
  const improved = diff < 0 ? lowerIsBetter : !lowerIsBetter;
  const Icon = diff > 0 ? ArrowUp : ArrowDown;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 text-xs font-semibold",
        improved ? "text-forest-600" : "text-clay-600",
      )}
    >
      <Icon className="h-3.5 w-3.5" />
      {diff > 0 ? "+" : ""}
      {diff}
    </span>
  );
}
