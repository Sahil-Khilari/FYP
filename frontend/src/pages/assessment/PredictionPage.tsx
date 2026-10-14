import type { ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowRight, CalendarClock, CalendarCheck2, CircleCheck, FileScan, FileEdit, Stethoscope } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { CKDStageIndicator } from "../../components/medical/CKDStageIndicator";
import { RiskBadge } from "../../components/medical/RiskBadge";
import { ProgressRing } from "../../components/medical/ProgressRing";
import { Disclaimer } from "../../components/medical/Disclaimer";
import { AssessmentTabs } from "../../components/medical/AssessmentTabs";
import { AssessmentMissing, ExampleBadge, MissingInputsNote, RiskCard, StageModelCard } from "../../components/medical/ModelCards";
import { useAssessment } from "../../data/assessmentStore";
import { STAGE_RECOMMENDATIONS, stageDescription } from "../../data/clinicalReference";
import { paths } from "../../routes/paths";
import { formatDateTime } from "../../utils/format";

export function PredictionPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const assessment = useAssessment(assessmentId);
  if (!assessment) return <AssessmentMissing />;

  const { prediction } = assessment;
  const description = stageDescription(prediction.stage);
  const recommendation = STAGE_RECOMMENDATIONS[prediction.stage];

  return (
    <div className="space-y-6">
      <AssessmentTabs assessmentId={assessment.assessment_id} />

      <Card className="rise-in overflow-hidden bg-gradient-to-br from-forest-700 to-forest-800 text-white dark:from-forest-500 dark:to-forest-400 dark:ring-1 dark:ring-white/10">
        <div className="flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-white/80">CKD Stage (KDIGO, from eGFR)</p>
            <p className="font-display mt-1 text-4xl font-semibold">Stage {prediction.stage}</p>
            <p className="mt-1 text-sm text-white/90">{description.description}</p>
            <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-white/80">
              <span className="inline-flex items-center gap-1">
                <CalendarClock className="h-3.5 w-3.5" /> {formatDateTime(assessment.created_at)}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-1">
                {assessment.input_source === "manual" ? <FileEdit className="h-3 w-3" /> : <FileScan className="h-3 w-3" />}
                {assessment.input_source === "manual" ? "Manual Entry" : "OCR Upload"}
              </span>
              {assessment.is_example && <ExampleBadge />}
            </div>
          </div>
          {prediction.confidence !== undefined && (
            <ProgressRing value={prediction.confidence} color="#ffffff" trackColor="rgba(255,255,255,0.25)" sublabel="Stage model agreement" size={120} inverted />
          )}
        </div>
      </Card>

      <MissingInputsNote prediction={prediction} />

      <Card className="rise-in">
        <p className="font-display mb-5 text-sm font-semibold text-ink-800">Five-Stage Progression</p>
        <CKDStageIndicator stage={prediction.stage} />
      </Card>

      <div className="stagger grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile
          label={prediction.egfr_source === "calculated" ? "eGFR (calculated, CKD-EPI 2021)" : "eGFR (entered)"}
          value={prediction.egfr !== undefined ? `${prediction.egfr} mL/min` : "--"}
        />
        <StatTile label="Creatinine" value={prediction.creatinine !== undefined ? `${prediction.creatinine} mg/dL` : "--"} />
        <StatTile
          label="1-Year Risk"
          value={prediction.risk ? `${(prediction.risk.probability * 100).toFixed(1)}%` : "--"}
        />
        <StatTile label="Overall Risk Level" value={prediction.risk_level ? <RiskBadge level={prediction.risk_level} /> : "--"} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <RiskCard prediction={prediction} />
        <StageModelCard prediction={prediction} />
      </div>

      <Card className="rise-in">
        <CardHeader title="Recommended Next Steps" subtitle="General guidance for this stage — not a substitute for your doctor's advice." />
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="flex items-start gap-3 rounded-lg bg-forest-50/60 p-4 text-sm text-ink-700">
            <CalendarCheck2 className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
            <div>
              <p className="font-semibold text-ink-800">Monitoring</p>
              <p className="mt-0.5">{recommendation.monitoring}</p>
            </div>
          </div>
          <div className="flex items-start gap-3 rounded-lg bg-clay-50/60 p-4 text-sm text-ink-700">
            <Stethoscope className="mt-0.5 h-4 w-4 shrink-0 text-clay-600" />
            <div>
              <p className="font-semibold text-ink-800">Specialist care</p>
              <p className="mt-0.5">{recommendation.action}</p>
            </div>
          </div>
        </div>
        <ul className="mt-4 space-y-2">
          {recommendation.checklist.map((item) => (
            <li key={item} className="flex items-start gap-2.5 text-sm text-ink-700">
              <CircleCheck className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
              {item}
            </li>
          ))}
        </ul>
      </Card>

      <div className="flex flex-col gap-3 sm:flex-row">
        <Link to={paths.explanation(assessment.assessment_id)} className="flex-1">
          <Button variant="outline" fullWidth icon={<ArrowRight className="h-4 w-4" />} className="justify-between">
            Why was this predicted?
          </Button>
        </Link>
        <Link to={paths.riskFactors(assessment.assessment_id)} className="flex-1">
          <Button variant="outline" fullWidth icon={<ArrowRight className="h-4 w-4" />} className="justify-between">
            View contributing factors
          </Button>
        </Link>
      </div>

      <Disclaimer />
    </div>
  );
}

function StatTile({ label, value }: { label: string; value: ReactNode }) {
  return (
    <Card padded className="hover-lift p-4">
      <p className="text-xs font-medium text-ink-400">{label}</p>
      <div className="mt-1.5 text-lg font-bold text-ink-900">{value}</div>
    </Card>
  );
}
