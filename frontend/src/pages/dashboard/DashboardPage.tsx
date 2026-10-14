import { Link } from "react-router-dom";
import { ArrowRight, CalendarClock, Droplet, Gauge, HeartPulse, Sparkles, TrendingUp } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { RiskBadge } from "../../components/medical/RiskBadge";
import { CKDStageIndicator } from "../../components/medical/CKDStageIndicator";
import { Disclaimer } from "../../components/medical/Disclaimer";
import { EgfrTrendChart } from "../../components/charts/EgfrTrendChart";
import { SAMPLE_PATIENT } from "../../data/sampleContent";
import { useAssessments } from "../../data/assessmentStore";
import { paths } from "../../routes/paths";
import { formatDate } from "../../utils/format";
import { STAGE_DESCRIPTIONS } from "../../data/clinicalReference";

export function DashboardPage() {
  const firstName = SAMPLE_PATIENT.name.split(" ")[0];
  const assessments = useAssessments();
  const latest = assessments[0];
  const previous = assessments[1];
  const stageInfo = STAGE_DESCRIPTIONS[latest.prediction.stage];
  const egfrDelta =
    previous?.prediction.egfr !== undefined && latest.prediction.egfr !== undefined
      ? Number((latest.prediction.egfr - previous.prediction.egfr).toFixed(1))
      : null;

  return (
    <div className="space-y-6">
      <div className="rise-in flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">CKD Health Assessment</p>
          <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Welcome back, {firstName}</h1>
          <p className="mt-1 text-sm text-ink-500">Review your kidney health assessments and start a new assessment.</p>
        </div>
        <Link to={paths.newAssessment}>
          <Button icon={<Sparkles className="h-4 w-4" />}>Start New Assessment</Button>
        </Link>
      </div>

      <div className="stagger grid grid-cols-2 gap-4 lg:grid-cols-4">
        <SummaryCard icon={Gauge} label="Current CKD Stage" value={`Stage ${latest.prediction.stage}`} hint={stageInfo.description} />
        <SummaryCard
          icon={TrendingUp}
          label="Latest eGFR"
          value={latest.prediction.egfr !== undefined ? `${latest.prediction.egfr} mL/min` : "--"}
          hint={egfrDelta !== null ? `${egfrDelta >= 0 ? "+" : ""}${egfrDelta} since last assessment` : undefined}
        />
        <SummaryCard
          label="1-Year Risk"
          icon={Droplet}
          value={latest.prediction.risk ? `${(latest.prediction.risk.probability * 100).toFixed(1)}%` : "--"}
          hint={latest.prediction.risk ? (latest.prediction.risk.task === "onset" ? "of developing CKD" : "of CKD progression") : undefined}
        />
        <SummaryCard
          icon={HeartPulse}
          label="Blood Pressure"
          value={latest.input_data.systolicBP && latest.input_data.diastolicBP ? `${latest.input_data.systolicBP}/${latest.input_data.diastolicBP}` : "--"}
          hint="mmHg"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="font-display text-sm font-semibold text-ink-800">Latest Assessment</p>
              <p className="text-xs text-ink-400">
                {formatDate(latest.created_at)} &middot; {latest.input_source === "manual" ? "Manual Entry" : "OCR Upload"}
              </p>
            </div>
            {latest.prediction.risk_level && <RiskBadge level={latest.prediction.risk_level} />}
          </div>
          <div className="mt-6">
            <CKDStageIndicator stage={latest.prediction.stage} />
          </div>
          <div className="mt-6 flex flex-wrap gap-2">
            <Link to={paths.prediction(latest.assessment_id)}>
              <Button size="sm" variant="outline">
                View Prediction
              </Button>
            </Link>
            <Link to={paths.explanation(latest.assessment_id)}>
              <Button size="sm" variant="outline">
                View Explanation
              </Button>
            </Link>
            <Link to={paths.riskFactors(latest.assessment_id)}>
              <Button size="sm" variant="outline">
                Risk Factors
              </Button>
            </Link>
          </div>
        </Card>

        <Card>
          <p className="font-display text-sm font-semibold text-ink-800">Kidney Health Trend</p>
          <p className="text-xs text-ink-400">eGFR across your assessments</p>
          <div className="mt-3">
            <EgfrTrendChart assessments={assessments} />
          </div>
        </Card>
      </div>

      <Card>
        <div className="flex items-center justify-between">
          <p className="font-display text-sm font-semibold text-ink-800">Recent Assessments</p>
          <Link to={paths.history} className="flex items-center gap-1 text-xs font-medium text-forest-600 hover:text-forest-700">
            View all <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="mt-4 divide-y divide-ink-100">
          {assessments.slice(0, 5).map((a) => (
            <Link
              key={a.assessment_id}
              to={paths.prediction(a.assessment_id)}
              className="-mx-2 flex items-center justify-between gap-4 rounded-lg px-2 py-3 first:pt-0 last:pb-0 hover:bg-ink-50"
            >
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 items-center justify-center rounded-full bg-forest-50 text-sm font-semibold text-forest-700">
                  S{a.prediction.stage}
                </div>
                <div>
                  <p className="text-sm font-medium text-ink-800">
                    Stage {a.prediction.stage} &middot; eGFR {a.prediction.egfr ?? "--"}
                  </p>
                  <p className="flex items-center gap-1 text-xs text-ink-400">
                    <CalendarClock className="h-3 w-3" /> {formatDate(a.created_at)}
                  </p>
                </div>
              </div>
              {a.prediction.risk_level && <RiskBadge level={a.prediction.risk_level} />}
            </Link>
          ))}
        </div>
      </Card>

      <Disclaimer />
    </div>
  );
}

function SummaryCard({
  icon: Icon,
  label,
  value,
  hint,
}: {
  icon: typeof Gauge;
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <Card padded className="hover-lift p-4 sm:p-5">
      <div className="flex items-center gap-2 text-ink-400">
        <Icon className="h-4 w-4" />
        <p className="text-xs font-medium">{label}</p>
      </div>
      <p className="mt-2 text-xl font-bold text-ink-900">{value}</p>
      {hint && <p className="mt-0.5 truncate text-xs text-ink-400">{hint}</p>}
    </Card>
  );
}
