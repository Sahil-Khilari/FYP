import { Link } from "react-router-dom";
import { AlertTriangle, FlaskConical, History, SearchX } from "lucide-react";
import { Card, CardHeader } from "../ui/Card";
import { Button } from "../ui/Button";
import { Alert, EmptyState } from "../ui/Feedback";
import { RiskBadge } from "./RiskBadge";
import type { HybridResult, PredictionResult, RiskEstimate } from "../../types";
import { RISK_FOLLOWUP_DETAIL, RISK_TASK_DETAIL, RISK_TASK_TITLE } from "../../data/riskText";
import { paths } from "../../routes/paths";
import { formatReportDate, formatRisk } from "../../utils/format";
import { cn } from "../../utils/cn";

const pct = (v: number) => `${(v * 100).toFixed(1)}%`;
const titleCase = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

const signed = (v: number, digits: number) => `${v > 0 ? "+" : ""}${v.toFixed(digits)}`;

/** Which model gave the risk, and the history it used (or why the follow-up model was not used). */
function ModelLine({ risk }: { risk: RiskEstimate }) {
  const h = risk.history;
  if (risk.model === "followup" && h) {
    return (
      <div className="mb-4 rounded-lg bg-forest-50/70 px-3 py-2.5 text-xs leading-relaxed text-ink-600">
        <p className="flex items-center gap-1.5 font-semibold text-forest-700">
          <History className="h-3.5 w-3.5" /> Follow-up model: used your earlier reports as history
        </p>
        <p className="mt-1">
          Previous report {formatReportDate(h.previous_report_date)} ({h.days_since_prev} days earlier): eGFR {h.egfr_prev.toFixed(1)}, change{" "}
          {signed(h.egfr_change_prev, 1)}
          {h.egfr_usual_12m !== null && h.egfr_change_usual_pct !== null && (
            <>
              {" "}
              &middot; usual 12-month eGFR {h.egfr_usual_12m.toFixed(1)} ({signed(h.egfr_change_usual_pct, 1)}%)
            </>
          )}
          {h.egfr_trend_per_year !== null && <> &middot; trend {signed(h.egfr_trend_per_year, 1)} per year</>} &middot; {h.n_followups} reports
          used.
        </p>
        {h.carried_forward.length > 0 && (
          <p className="mt-1 text-ink-500">
            Not on this report, taken from an earlier one (within a year):{" "}
            {h.carried_forward.map((c) => `${c.field} ${c.value} (${formatReportDate(c.report_date)})`).join(", ")}.
          </p>
        )}
      </div>
    );
  }
  return (
    <p className="mb-4 rounded-lg bg-ink-50 px-3 py-2.5 text-xs leading-relaxed text-ink-500">
      <span className="font-semibold text-ink-600">Snapshot model (this report only).</span>
      {risk.fallback_reason && <> The follow-up model was not used: {risk.fallback_reason}.</>}
    </p>
  );
}

export function RiskCard({ prediction }: { prediction: PredictionResult }) {
  const risk = prediction.risk;
  if (!risk) return null;
  const followup = risk.model === "followup";
  return (
    <Card className="rise-in">
      <CardHeader
        title={RISK_TASK_TITLE[risk.task]}
        subtitle={risk.outcome ? `${risk.outcome}, estimated by the trained ReLU neural network.` : "Estimated by the trained ReLU neural network."}
        action={prediction.risk_level ? <RiskBadge level={prediction.risk_level} /> : undefined}
      />
      <ModelLine risk={risk} />
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-display text-4xl font-semibold text-ink-900">{formatRisk(risk.probability)}</p>
          <p className="mt-1 text-xs text-ink-400">
            Decision threshold {pct(risk.cutoff)} &middot; model ROC-AUC on held-out test patients {risk.model_test_roc_auc.toFixed(3)}
          </p>
        </div>
        <div className="h-2 w-full overflow-hidden rounded-full bg-ink-100 sm:max-w-xs">
          <div className="h-full rounded-full bg-clay-500 transition-all duration-700 ease-out" style={{ width: `${Math.max(1, risk.probability * 100)}%` }} />
        </div>
      </div>
      {risk.note && (
        <div className="mt-4">
          <Alert title="Kidney failure range">{risk.note}</Alert>
        </div>
      )}
      <p className="mt-4 text-sm leading-relaxed text-ink-600">{(followup ? RISK_FOLLOWUP_DETAIL : RISK_TASK_DETAIL)[risk.task]}</p>
      <p className="mt-2 text-xs leading-relaxed text-ink-400">
        Risk level is relative to the model&apos;s decision threshold: low below half of it, moderate below it, high above it,
        very high above the midpoint between the threshold and 100%.
      </p>
    </Card>
  );
}

const BAND_STYLE: Record<string, string> = {
  "lower concern": "bg-forest-50 text-forest-700",
  moderate: "bg-amber-50 text-amber-700",
  high: "bg-clay-50 text-clay-700",
  "very high": "bg-clay-100 text-clay-800",
};

/** Clinical assessment score, the 50:50 hybrid score and the clinical alerts (follow-up model only). */
export function HybridCard({ hybrid }: { hybrid: HybridResult }) {
  const assessed = hybrid.criteria.filter((c) => c.status !== "not assessable");
  return (
    <Card className="rise-in">
      <CardHeader
        title="Hybrid Score: 50% Clinical + 50% ML"
        subtitle={`Outcome: ${hybrid.outcome} (${hybrid.window}).`}
        action={
          hybrid.band ? (
            <span className={cn("rounded-full px-2.5 py-1 text-xs font-semibold capitalize", BAND_STYLE[hybrid.band] ?? "bg-ink-100 text-ink-600")}>
              {hybrid.band}
            </span>
          ) : undefined
        }
      />
      {hybrid.alert_reasons.length > 0 && (
        <div className="mb-4 rounded-lg border border-clay-200 bg-clay-50 px-3 py-2.5 text-sm text-clay-700">
          <p className="flex items-center gap-1.5 font-semibold">
            <AlertTriangle className="h-4 w-4" /> Clinical alert
          </p>
          <ul className="mt-1 list-disc pl-5">
            {hybrid.alert_reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="rounded-lg bg-ink-50 p-3">
          <p className="text-xs text-ink-500">Hybrid score</p>
          <p className="font-display text-2xl font-semibold text-ink-900">{hybrid.final_score !== null ? `${hybrid.final_score} / 100` : "--"}</p>
          <p className="text-[11px] text-ink-400">threshold {hybrid.threshold.toFixed(1)}</p>
        </div>
        <div className="rounded-lg bg-ink-50 p-3">
          <p className="text-xs text-ink-500">Clinical score</p>
          <p className="font-display text-2xl font-semibold text-ink-900">{hybrid.clinical_score !== null ? `${hybrid.clinical_score} / 100` : "--"}</p>
          <p className="text-[11px] text-ink-400">
            {hybrid.criteria_met} of {hybrid.criteria_assessable} assessable criteria met
          </p>
        </div>
        <div className="rounded-lg bg-ink-50 p-3">
          <p className="text-xs text-ink-500">ML probability</p>
          <p className="font-display text-2xl font-semibold text-ink-900">{hybrid.ml_probability_pct}%</p>
          <p className="text-[11px] text-ink-400">{hybrid.ml_model}</p>
        </div>
      </div>
      {hybrid.unavailable && <p className="mt-3 text-sm text-ink-600">{hybrid.unavailable}</p>}
      <ul className="mt-4 grid gap-1.5 text-xs sm:grid-cols-2">
        {assessed.map((c) => (
          <li key={c.key} className={cn("flex items-start gap-1.5", c.status === "met" ? "font-medium text-clay-700" : "text-ink-500")}>
            <span className="mt-[3px] h-2 w-2 shrink-0 rounded-full" style={{ background: c.status === "met" ? "currentColor" : "transparent", border: "1px solid currentColor" }} />
            {c.description}
          </li>
        ))}
      </ul>
      <p className="mt-3 text-[11px] leading-relaxed text-ink-400">
        {hybrid.not_on_form} {hybrid.band_note} {hybrid.disclaimer}
      </p>
    </Card>
  );
}

export function StageModelCard({ prediction }: { prediction: PredictionResult }) {
  const sm = prediction.stage_model;
  if (!sm) return null;
  return (
    <Card className="rise-in">
      <CardHeader
        title="Stage Model Check"
        subtitle="A second ReLU network, trained to predict the stage from creatinine, age, sex and the other values (but not eGFR)."
      />
      <div className="space-y-3">
        {sm.classes.map((cls, i) => (
          <div key={cls}>
            <div className="flex items-center justify-between text-sm">
              <span className={i === sm.predicted ? "font-semibold text-ink-900" : "text-ink-600"}>{titleCase(cls)}</span>
              <span className="font-medium text-ink-700">{pct(sm.probabilities[i])}</span>
            </div>
            <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-ink-100">
              <div
                className={i === sm.predicted ? "h-full rounded-full bg-forest-600" : "h-full rounded-full bg-ink-300"}
                style={{ width: `${sm.probabilities[i] * 100}%` }}
              />
            </div>
          </div>
        ))}
      </div>
      <p className="mt-4 text-xs leading-relaxed text-ink-400">
        It predicts the same three stages (mild, moderate, severe). Agreement is the probability it gives to the stage found from eGFR.
      </p>
    </Card>
  );
}

export function MissingInputsNote({ prediction }: { prediction: PredictionResult }) {
  const missing = prediction.missing_inputs ?? [];
  if (missing.length === 0) return null;
  return (
    <Alert tone="warning" title={`${missing.length} value${missing.length > 1 ? "s" : ""} used by the models ${missing.length > 1 ? "were" : "was"} not provided`}>
      The models were trained on patients who mostly had these values recorded, so leaving them out makes the estimate less
      reliable: {missing.join(", ")}. (Pedal edema, appetite and anemia are recorded for your doctor but are not used by the
      models.)
    </Alert>
  );
}

export function ExampleBadge() {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-ink-100 px-2.5 py-0.5 text-[11px] font-medium text-ink-600">
      <FlaskConical className="h-3 w-3" /> Example patient
    </span>
  );
}

export function AssessmentMissing() {
  return (
    <Card>
      <EmptyState
        icon={<SearchX className="h-5 w-5" />}
        title="Assessment not found"
        description="This assessment is not saved in this browser. Assessments are stored locally, so they are not shared between browsers or devices."
        action={
          <div className="flex gap-2">
            <Link to={paths.history}>
              <Button size="sm" variant="outline">View History</Button>
            </Link>
            <Link to={paths.newAssessment}>
              <Button size="sm">New Assessment</Button>
            </Link>
          </div>
        }
      />
    </Card>
  );
}
