import { useParams } from "react-router-dom";
import { Clock, Gauge, ListChecks } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/Feedback";
import { AssessmentTabs } from "../../components/medical/AssessmentTabs";
import { ProgressRing } from "../../components/medical/ProgressRing";
import { AssessmentMissing, RiskCard } from "../../components/medical/ModelCards";
import { useAssessment } from "../../data/assessmentStore";
import { RISK_EVENT } from "../../data/riskText";

export function OutcomePage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const assessment = useAssessment(assessmentId);
  if (!assessment) return <AssessmentMissing />;
  const outcome = assessment.prediction.outcome;
  const event = assessment.prediction.risk ? RISK_EVENT[assessment.prediction.risk.task] : "CKD event";

  return (
    <div className="space-y-6">
      <AssessmentTabs assessmentId={assessment.assessment_id} />

      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Estimated Outcome</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Estimated Outcome</h1>
      </div>

      {!outcome ? (
        <Card>
          <EmptyState title="Outcome prediction unavailable" description="The model did not return an outcome estimate for this assessment." />
        </Card>
      ) : (
        <>
          <Card className="rise-in flex flex-col items-center gap-6 py-8 text-center sm:flex-row sm:justify-center sm:text-left">
            <ProgressRing value={outcome.survival_probability} size={160} strokeWidth={12} sublabel={`No ${event} in 1 year`} />
            <div className="max-w-xs">
              <p className="text-sm font-semibold text-ink-800">
                {(outcome.survival_probability * 100).toFixed(1)}% estimated probability of no {event} within 1 year
              </p>
              <p className="mt-2 text-sm leading-relaxed text-ink-500">
                This is one minus the model&apos;s estimated 1-year {event} risk. It is a model-generated estimate based on the
                values provided, not a medical prognosis, and should be interpreted by a qualified healthcare professional.
              </p>
            </div>
          </Card>

          <div className="stagger grid gap-4 sm:grid-cols-2">
            <Card padded className="hover-lift p-4">
              <div className="flex items-center gap-2 text-ink-400">
                <Clock className="h-4 w-4" />
                <p className="text-xs font-medium">Time Horizon</p>
              </div>
              <p className="mt-1.5 text-base font-semibold text-ink-900">{outcome.time_horizon}</p>
            </Card>
            <Card padded className="hover-lift p-4">
              <div className="flex items-center gap-2 text-ink-400">
                <Gauge className="h-4 w-4" />
                <p className="text-xs font-medium">Model ROC-AUC (held-out test patients)</p>
              </div>
              <p className="mt-1.5 text-base font-semibold text-ink-900">
                {outcome.model_confidence !== undefined ? outcome.model_confidence.toFixed(3) : "Not provided"}
              </p>
            </Card>
          </div>

          {outcome.contributing_factors && outcome.contributing_factors.length > 0 && (
            <Card className="rise-in">
              <CardHeader title="Values Raising the Estimated Risk" />
              <ul className="space-y-2">
                {outcome.contributing_factors.map((factor) => (
                  <li key={factor} className="flex items-center gap-2.5 text-sm text-ink-700">
                    <ListChecks className="h-4 w-4 shrink-0 text-forest-600" />
                    {factor}
                  </li>
                ))}
              </ul>
            </Card>
          )}
          <RiskCard prediction={assessment.prediction} />
        </>
      )}
    </div>
  );
}
