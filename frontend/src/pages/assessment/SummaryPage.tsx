import type { ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { CheckCircle2, Download, FileEdit, FileScan, History, Sparkles } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { RiskBadge } from "../../components/medical/RiskBadge";
import { Disclaimer } from "../../components/medical/Disclaimer";
import { AssessmentTabs } from "../../components/medical/AssessmentTabs";
import { AssessmentMissing, ExampleBadge } from "../../components/medical/ModelCards";
import { useAssessment } from "../../data/assessmentStore";
import { RISK_EVENT } from "../../data/riskText";
import { paths } from "../../routes/paths";
import { formatDateTime } from "../../utils/format";

export function SummaryPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const assessment = useAssessment(assessmentId);
  if (!assessment) return <AssessmentMissing />;
  const { prediction } = assessment;
  const event = prediction.risk ? RISK_EVENT[prediction.risk.task] : "CKD event";

  return (
    <div className="space-y-6">
      <div className="print:hidden">
        <AssessmentTabs assessmentId={assessment.assessment_id} />
      </div>

      <div className="hidden text-center print:block">
        <p className="font-display text-lg font-semibold">CKD Assessment Report</p>
        <p className="text-sm">AI-assisted assessment only — not a medical diagnosis.</p>
      </div>

      <Card className="rise-in flex flex-col items-center gap-2 bg-forest-50/60 py-6 text-center print:hidden">
        <div className="flex h-11 w-11 items-center justify-center rounded-full bg-forest-100 text-forest-600">
          <CheckCircle2 className="h-6 w-6" />
        </div>
        <p className="font-display text-base font-semibold text-ink-900">{assessment.is_example ? "Example Assessment" : "Assessment Saved"}</p>
        <p className="text-sm text-ink-500">
          {assessment.is_example
            ? "A built-in example patient. Its results are calculated by the same models as a new assessment."
            : "This assessment is saved in this browser's assessment history."}
        </p>
      </Card>

      <Card className="rise-in">
        <CardHeader
          title="Patient Assessment"
          subtitle={
            <span className="inline-flex flex-wrap items-center gap-2">
              Assessment ID: {assessment.assessment_id}
              {assessment.is_example && <ExampleBadge />}
            </span>
          }
          action={
            <span className="inline-flex items-center gap-1.5 rounded-full bg-ink-100 px-3 py-1 text-xs font-medium text-ink-600">
              {assessment.input_source === "manual" ? <FileEdit className="h-3.5 w-3.5" /> : <FileScan className="h-3.5 w-3.5" />}
              {assessment.input_source === "manual" ? "Manual" : "OCR"}
            </span>
          }
        />

        <dl className="grid grid-cols-2 gap-4 border-y border-ink-100 py-4 sm:grid-cols-3">
          <SummaryStat label="Date & Time" value={formatDateTime(assessment.created_at)} />
          <SummaryStat label="Predicted Stage" value={`Stage ${prediction.stage}`} />
          <SummaryStat label="Stage Model Agreement" value={prediction.confidence !== undefined ? `${Math.round(prediction.confidence * 100)}%` : "Not provided"} />
          <SummaryStat label="eGFR" value={prediction.egfr !== undefined ? `${prediction.egfr} mL/min` : "--"} />
          <SummaryStat label="Creatinine" value={prediction.creatinine !== undefined ? `${prediction.creatinine} mg/dL` : "--"} />
          <SummaryStat label="Risk Level" value={prediction.risk_level ? <RiskBadge level={prediction.risk_level} /> : "--"} />
          <SummaryStat label="1-Year Risk" value={prediction.risk ? `${(prediction.risk.probability * 100).toFixed(1)}% (${event})` : "--"} />
        </dl>

        <div className="pt-4">
          <p className="mb-2 text-sm font-semibold text-ink-800">Major Contributing Factors</p>
          {prediction.feature_importance && prediction.feature_importance.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {[...prediction.feature_importance]
                .sort((a, b) => b.importance - a.importance)
                .slice(0, 4)
                .map((f) => (
                  <span key={f.feature} className="rounded-full bg-forest-50 px-3 py-1 text-xs font-medium text-forest-700">
                    {f.feature} &middot; {Math.round(f.importance * 100)}%
                  </span>
                ))}
            </div>
          ) : (
            <p className="text-sm text-ink-500">Feature importance unavailable for this assessment.</p>
          )}
        </div>

        {prediction.outcome && (
          <div className="pt-4">
            <p className="mb-1 text-sm font-semibold text-ink-800">Estimated Outcome</p>
            <p className="text-sm text-ink-600">
              {(prediction.outcome.survival_probability * 100).toFixed(1)}% estimated probability of no {event} ({prediction.outcome.time_horizon})
            </p>
          </div>
        )}
      </Card>

      <div className="stagger grid gap-3 sm:grid-cols-2 print:hidden">
        <Link to={paths.prediction(assessment.assessment_id)}>
          <Button variant="outline" fullWidth>
            View Assessment
          </Button>
        </Link>
        <Link to={paths.history}>
          <Button variant="outline" fullWidth icon={<History className="h-4 w-4" />}>
            View Assessment History
          </Button>
        </Link>
        <Button variant="outline" fullWidth icon={<Download className="h-4 w-4" />} onClick={() => window.print()}>
          Download / Print Report
        </Button>
        <Link to={paths.newAssessment}>
          <Button fullWidth icon={<Sparkles className="h-4 w-4" />}>
            Start New Assessment
          </Button>
        </Link>
      </div>

      <div className="print:hidden">
        <Disclaimer />
      </div>
      <p className="hidden text-xs print:block">
        AI-assisted assessment only. This tool does not replace professional medical evaluation. Discuss any
        concerning results with a qualified healthcare professional.
      </p>
    </div>
  );
}

function SummaryStat({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-medium text-ink-400">{label}</dt>
      <dd className="mt-0.5 text-sm font-semibold text-ink-800">{value}</dd>
    </div>
  );
}
