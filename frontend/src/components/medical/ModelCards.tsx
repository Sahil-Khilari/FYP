import { Link } from "react-router-dom";
import { FlaskConical, SearchX } from "lucide-react";
import { Card, CardHeader } from "../ui/Card";
import { Button } from "../ui/Button";
import { Alert, EmptyState } from "../ui/Feedback";
import { RiskBadge } from "./RiskBadge";
import type { PredictionResult } from "../../types";
import { RISK_TASK_DETAIL, RISK_TASK_TITLE } from "../../data/riskText";
import { paths } from "../../routes/paths";

const pct = (v: number) => `${(v * 100).toFixed(1)}%`;
const titleCase = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export function RiskCard({ prediction }: { prediction: PredictionResult }) {
  const risk = prediction.risk;
  if (!risk) return null;
  return (
    <Card className="rise-in">
      <CardHeader
        title={RISK_TASK_TITLE[risk.task]}
        subtitle="Estimated by the trained ReLU neural network."
        action={prediction.risk_level ? <RiskBadge level={prediction.risk_level} /> : undefined}
      />
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-display text-4xl font-semibold text-ink-900">{pct(risk.probability)}</p>
          <p className="mt-1 text-xs text-ink-400">
            Decision threshold {pct(risk.cutoff)} &middot; model ROC-AUC on held-out test patients {risk.model_test_roc_auc.toFixed(3)}
          </p>
        </div>
        <div className="h-2 w-full overflow-hidden rounded-full bg-ink-100 sm:max-w-xs">
          <div className="h-full rounded-full bg-clay-500 transition-all duration-700 ease-out" style={{ width: `${Math.max(1, risk.probability * 100)}%` }} />
        </div>
      </div>
      <p className="mt-4 text-sm leading-relaxed text-ink-600">{RISK_TASK_DETAIL[risk.task]}</p>
      <p className="mt-2 text-xs leading-relaxed text-ink-400">
        Risk level is relative to the model&apos;s decision threshold: low below half of it, moderate below it, high above it,
        very high above the midpoint between the threshold and 100%.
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
        subtitle="A second ReLU network estimates severity without seeing creatinine or eGFR, from the other values only."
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
        Agreement is the probability this model gives to the severity group of the eGFR-based stage.
      </p>
    </Card>
  );
}

export function MissingInputsNote({ prediction }: { prediction: PredictionResult }) {
  const missing = prediction.missing_inputs ?? [];
  if (missing.length === 0) return null;
  return (
    <Alert tone="warning" title={`${missing.length} optional value${missing.length > 1 ? "s were" : " was"} not provided`}>
      The models were trained on patients who mostly had these values recorded, so leaving them out makes the estimate less
      reliable: {missing.join(", ")}.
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
