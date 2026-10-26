import { Link, Navigate, useParams } from "react-router-dom";
import { AlertTriangle, ArrowDown, ArrowLeft, ArrowUp, FileEdit, FileScan, Minus } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { RiskBadge } from "../../components/medical/RiskBadge";
import { CKDStageIndicator } from "../../components/medical/CKDStageIndicator";
import { byReportDate, useAssessments } from "../../data/assessmentStore";
import { paths } from "../../routes/paths";
import { daysBetween, formatReportDate } from "../../utils/format";
import { STAGE_GROUPS, stageGroup } from "../../data/clinicalReference";
import type { Assessment, RiskEstimate, RiskTask } from "../../types";
import { cn } from "../../utils/cn";

/** What each risk is the chance of (saved results from before the server named it fall back to this). */
const OUTCOME: Record<RiskTask, string> = {
  onset: "1-year chance of developing CKD",
  progression: "1-year chance of progression (eGFR falls 40% or more, or kidney failure)",
};
const OUTCOME_SHORT: Record<RiskTask, string> = { onset: "CKD onset", progression: "progression" };

function outcomeOf(risk: RiskEstimate) {
  return risk.outcome ?? OUTCOME[risk.task];
}

function modelOf(risk: RiskEstimate) {
  return risk.model === "followup" ? "Follow-up model (with earlier reports)" : "Snapshot model (this report only)";
}

type Row = { label: string; unit: string; digits: number; a?: number | null; b?: number | null; better: "higher" | "lower" };

export function ComparePage() {
  const { idA, idB } = useParams<{ idA: string; idB: string }>();
  const all = useAssessments();
  const a = all.find((x) => x.assessment_id === idA);
  const b = all.find((x) => x.assessment_id === idB);

  if (!a || !b) return <Navigate to={paths.history} replace />;

  // The earlier report (by blood-test date) on the left, so changes read A -> B over time.
  const [earlier, later] = byReportDate(a, b) > 0 ? [a, b] : [b, a];
  const gapDays = daysBetween(earlier.report_date, later.report_date);

  const rows: Row[] = [
    { label: "eGFR", unit: "mL/min/1.73m²", digits: 1, a: earlier.prediction.egfr, b: later.prediction.egfr, better: "higher" },
    { label: "Creatinine", unit: "mg/dL", digits: 2, a: earlier.input_data.serumCreatinine, b: later.input_data.serumCreatinine, better: "lower" },
    { label: "Systolic BP", unit: "mmHg", digits: 0, a: earlier.input_data.systolicBP, b: later.input_data.systolicBP, better: "lower" },
    { label: "Diastolic BP", unit: "mmHg", digits: 0, a: earlier.input_data.diastolicBP, b: later.input_data.diastolicBP, better: "lower" },
  ];
  const stageA = stageGroup(earlier.prediction.stage);
  const stageB = stageGroup(later.prediction.stage);

  return (
    <div className="space-y-6">
      <div className="rise-in">
        <Link to={paths.history} className="mb-2 inline-flex items-center gap-1.5 text-sm font-medium text-ink-500 hover:text-ink-800">
          <ArrowLeft className="h-4 w-4" /> Back to History
        </Link>
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Assessment History</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Compare Reports</h1>
        <p className="mt-1 text-sm text-ink-500">
          Report of {formatReportDate(earlier.report_date)} compared with report of {formatReportDate(later.report_date)}:{" "}
          {gapDays === 0 ? "same day" : `${gapDays} days apart (about ${(gapDays / 30.44).toFixed(1)} months)`}.
        </p>
      </div>

      <div className="stagger grid gap-6 sm:grid-cols-2">
        <AssessmentSummaryCard assessment={earlier} label="Earlier report" />
        <AssessmentSummaryCard assessment={later} label="Later report" />
      </div>

      <Card padded={false} className="rise-in">
        <div className="border-b border-ink-100 px-5 py-4 sm:px-6">
          <CardHeader title="What Changed" subtitle="Earlier report on the left, later report on the right; change shown in units and in percent." />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[600px] text-left text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-xs font-semibold uppercase tracking-wide text-ink-400">
                <th className="px-5 py-3 sm:px-6">Value</th>
                <th className="px-3 py-3">{formatReportDate(earlier.report_date)}</th>
                <th className="px-3 py-3">{formatReportDate(later.report_date)}</th>
                <th className="px-3 py-3">Change</th>
                <th className="px-3 py-3">Change (%)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ink-100">
              <tr>
                <td className="px-5 py-3.5 font-medium text-ink-700 sm:px-6">Stage</td>
                <td className="px-3 py-3.5 text-ink-600">{stageA.name}</td>
                <td className="px-3 py-3.5 text-ink-600">{stageB.name}</td>
                <td className="px-3 py-3.5" colSpan={2}>
                  {stageA.index === stageB.index ? (
                    <span className="inline-flex items-center gap-1 text-xs font-medium text-ink-500">
                      <Minus className="h-3.5 w-3.5" /> No change
                    </span>
                  ) : (
                    <span className={cn("text-xs font-semibold", stageB.index > stageA.index ? "text-clay-600" : "text-forest-600")}>
                      {STAGE_GROUPS[stageA.index].name} → {STAGE_GROUPS[stageB.index].name}
                    </span>
                  )}
                </td>
              </tr>
              {rows.map((row) => (
                <tr key={row.label}>
                  <td className="px-5 py-3.5 font-medium text-ink-700 sm:px-6">{row.label}</td>
                  <td className="px-3 py-3.5 text-ink-600">{show(row.a, row)}</td>
                  <td className="px-3 py-3.5 text-ink-600">{show(row.b, row)}</td>
                  <td className="px-3 py-3.5">
                    <Delta row={row} />
                  </td>
                  <td className="px-3 py-3.5">
                    <Delta row={row} percent />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <RiskComparison earlier={earlier} later={later} />
    </div>
  );
}

function show(v: number | null | undefined, row: Row) {
  return v === null || v === undefined ? "--" : `${v.toFixed(row.digits)} ${row.unit}`;
}

function Delta({ row, percent = false }: { row: Row; percent?: boolean }) {
  const { a, b } = row;
  if (a === null || a === undefined || b === null || b === undefined || (percent && a === 0)) return <span className="text-ink-400">--</span>;
  const diff = percent ? ((b - a) / a) * 100 : b - a;
  const digits = percent ? 1 : row.digits;
  if (Number(diff.toFixed(digits)) === 0) {
    return (
      <span className="inline-flex items-center gap-1 text-xs font-medium text-ink-500">
        <Minus className="h-3.5 w-3.5" /> No change
      </span>
    );
  }
  const improved = diff > 0 ? row.better === "higher" : row.better === "lower";
  const Icon = diff > 0 ? ArrowUp : ArrowDown;
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs font-semibold", improved ? "text-forest-600" : "text-clay-600")}>
      <Icon className="h-3.5 w-3.5" />
      {diff > 0 ? "+" : ""}
      {diff.toFixed(digits)}
      {percent ? "%" : ` ${row.unit}`}
    </span>
  );
}

/** Each report's risk with its own outcome; a change is shown only for the same outcome and model. */
function RiskComparison({ earlier, later }: { earlier: Assessment; later: Assessment }) {
  const ra = earlier.prediction.risk;
  const rb = later.prediction.risk;
  if (!ra || !rb) return null;
  const sameOutcome = ra.task === rb.task;
  const sameModel = (ra.model ?? "snapshot") === (rb.model ?? "snapshot");
  const diff = (rb.probability - ra.probability) * 100;

  return (
    <Card className="rise-in">
      <CardHeader title="1-Year Risk" subtitle="Each risk is the chance of its own outcome, from the model used for that report." />
      <div className="grid gap-4 sm:grid-cols-2">
        {[
          { label: formatReportDate(earlier.report_date), risk: ra },
          { label: formatReportDate(later.report_date), risk: rb },
        ].map(({ label, risk }) => (
          <div key={label} className="rounded-xl border border-ink-100 p-4">
            <p className="text-xs font-semibold uppercase tracking-wide text-ink-400">{label}</p>
            <p className="mt-1 text-sm font-medium text-ink-700">{outcomeOf(risk)}</p>
            <p className="font-display mt-1 text-2xl font-semibold text-ink-900">{(risk.probability * 100).toFixed(1)}%</p>
            <p className="mt-1 text-xs text-ink-400">{modelOf(risk)}</p>
          </div>
        ))}
      </div>
      <div className="mt-4 text-sm">
        {!sameOutcome ? (
          <p className="flex items-start gap-2 rounded-lg bg-clay-50 px-3 py-2 text-clay-700">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            Risks not comparable — outcome changed from {OUTCOME_SHORT[ra.task]} to {OUTCOME_SHORT[rb.task]}.
          </p>
        ) : !sameModel ? (
          <p className="flex items-start gap-2 rounded-lg bg-ink-50 px-3 py-2 text-ink-600">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            Risks not comparable — same outcome, but different models (one used earlier reports as history, the other did not).
          </p>
        ) : (
          <p className="text-ink-600">
            Change (same outcome and model):{" "}
            <span className={cn("font-semibold", diff > 0 ? "text-clay-600" : diff < 0 ? "text-forest-600" : "text-ink-500")}>
              {diff > 0 ? "+" : ""}
              {diff.toFixed(1)} percentage points
            </span>
          </p>
        )}
      </div>
    </Card>
  );
}

function AssessmentSummaryCard({ assessment, label }: { assessment: Assessment; label: string }) {
  const { prediction } = assessment;
  return (
    <Card className="hover-lift">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-ink-400">{label}</p>
          <p className="mt-0.5 text-sm text-ink-500">{formatReportDate(assessment.report_date)}</p>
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
        <p className="font-display text-lg font-semibold text-ink-900">{stageGroup(prediction.stage).name} stage</p>
        {prediction.risk_level && <RiskBadge level={prediction.risk_level} />}
      </div>
    </Card>
  );
}
