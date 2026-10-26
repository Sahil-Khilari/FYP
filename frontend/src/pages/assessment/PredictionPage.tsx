import type { ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowRight, CalendarClock, CalendarCheck2, CircleCheck, FileScan, FileEdit, Lightbulb, Stethoscope } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { CKDStageIndicator } from "../../components/medical/CKDStageIndicator";
import { RiskBadge } from "../../components/medical/RiskBadge";
import { ProgressRing } from "../../components/medical/ProgressRing";
import { Disclaimer } from "../../components/medical/Disclaimer";
import { AssessmentTabs } from "../../components/medical/AssessmentTabs";
import { AssessmentMissing, ExampleBadge, HybridCard, MissingInputsNote, RiskCard, StageModelCard } from "../../components/medical/ModelCards";
import { useAssessment } from "../../data/assessmentStore";
import { STAGE_RECOMMENDATIONS, stageGroup } from "../../data/clinicalReference";
import { paths } from "../../routes/paths";
import { EGFR_UNIT, formatReportDate, formatRisk } from "../../utils/format";

export function PredictionPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const assessment = useAssessment(assessmentId);
  if (!assessment) return <AssessmentMissing />;

  const { prediction } = assessment;
  const group = stageGroup(prediction.stage);
  const recommendation = STAGE_RECOMMENDATIONS[group.index];

  return (
    <div className="space-y-6">
      <AssessmentTabs assessmentId={assessment.assessment_id} />

      <Card className="rise-in overflow-hidden bg-gradient-to-br from-forest-700 to-forest-800 text-white dark:from-forest-500 dark:to-forest-400 dark:ring-1 dark:ring-white/10">
        <div className="flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-white/80">CKD Stage (from eGFR)</p>
            <p className="font-display mt-1 text-4xl font-semibold">{group.name}</p>
            <p className="mt-1 text-sm text-white/90">
              {group.categories} &middot; {group.egfrRange}. {group.description}
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-white/80">
              <span className="inline-flex items-center gap-1">
                <CalendarClock className="h-3.5 w-3.5" /> Report of {formatReportDate(assessment.report_date)}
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

      <Link
        to={paths.understand(assessment.assessment_id)}
        className="rise-in group flex items-center justify-between gap-4 rounded-xl border border-forest-200 bg-forest-50/70 p-4 transition-colors hover:bg-forest-50"
      >
        <span className="flex items-start gap-3">
          <Lightbulb className="mt-0.5 h-5 w-5 shrink-0 text-forest-600" />
          <span>
            <span className="block text-sm font-semibold text-ink-900">Not sure what these numbers mean?</span>
            <span className="block text-sm text-ink-600">
              See each result explained in plain language, with what is normal and how each value affected your estimate.
            </span>
          </span>
        </span>
        <ArrowRight className="h-4 w-4 shrink-0 text-forest-700 transition-transform group-hover:translate-x-0.5" />
      </Link>

      <Card className="rise-in">
        <p className="font-display mb-5 text-sm font-semibold text-ink-800">Three-Stage Scale</p>
        <CKDStageIndicator stage={prediction.stage} />
      </Card>

      <div className="stagger grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile
          label={prediction.egfr_source === "calculated" ? "eGFR (calculated, CKD-EPI 2021)" : "eGFR (entered)"}
          value={prediction.egfr !== undefined ? `${prediction.egfr} ${EGFR_UNIT}` : "--"}
        />
        <StatTile label="Creatinine" value={prediction.creatinine !== undefined ? `${prediction.creatinine} mg/dL` : "--"} />
        <StatTile
          label="1-Year Risk"
          value={prediction.risk ? formatRisk(prediction.risk.probability) : "--"}
        />
        <StatTile label="Overall Risk Level" value={prediction.risk_level ? <RiskBadge level={prediction.risk_level} /> : "--"} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <RiskCard prediction={prediction} />
        <StageModelCard prediction={prediction} />
      </div>

      {prediction.hybrid && <HybridCard hybrid={prediction.hybrid} />}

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
