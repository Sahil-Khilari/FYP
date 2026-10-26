import { useParams } from "react-router-dom";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/Feedback";
import { AssessmentTabs } from "../../components/medical/AssessmentTabs";
import { Disclaimer } from "../../components/medical/Disclaimer";
import { FeatureImportanceChart } from "../../components/charts/FeatureImportanceChart";
import { AssessmentMissing, MissingInputsNote } from "../../components/medical/ModelCards";
import { useAssessment } from "../../data/assessmentStore";
import { RISK_EVENT } from "../../data/riskText";
import type { FeatureImportance } from "../../types";
import { cn } from "../../utils/cn";
import { PLAIN_FACTORS, surprisingNote } from "../../data/plainLanguage";

const DIRECTION_META: Record<NonNullable<FeatureImportance["direction"]>, { label: string; icon: typeof ArrowUpRight; className: string }> = {
  increases_risk: { label: "Increases risk", icon: ArrowUpRight, className: "text-clay-700 bg-clay-50" },
  decreases_risk: { label: "Decreases risk", icon: ArrowDownRight, className: "text-forest-700 bg-forest-50" },
  neutral: { label: "Neutral impact", icon: Minus, className: "text-ink-600 bg-ink-100" },
};

export function RiskFactorsPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const assessment = useAssessment(assessmentId);
  if (!assessment) return <AssessmentMissing />;
  const featureImportance = assessment.prediction.feature_importance;
  const event = assessment.prediction.risk ? RISK_EVENT[assessment.prediction.risk.task] : "CKD";

  return (
    <div className="space-y-6">
      <AssessmentTabs assessmentId={assessment.assessment_id} />

      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Risk Factors</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Factors Influencing Your Prediction</h1>
        <p className="mt-1 text-sm text-ink-500">
          How much each entered value moves this assessment&apos;s estimated 1-year {event} risk, compared with a typical patient
          the model learned from. Calculated with SHAP: exact Shapley values over all combinations of the entered values.
        </p>
      </div>

      <MissingInputsNote prediction={assessment.prediction} />

      {!featureImportance || featureImportance.length === 0 ? (
        <Card>
          <EmptyState title="Feature importance unavailable for this assessment." />
        </Card>
      ) : (
        <>
          <Card className="rise-in">
            <CardHeader
              title="SHAP Contributions"
              subtitle={`Change in the estimated ${event} risk, in percentage points, compared with a typical patient. Right raises it, left lowers it.`}
            />
            <FeatureImportanceChart data={featureImportance} />
          </Card>

          <div className="stagger grid gap-4 sm:grid-cols-2">
            {[...featureImportance]
              .sort((a, b) => b.importance - a.importance)
              .map((f) => {
                const meta = f.direction ? DIRECTION_META[f.direction] : null;
                const Icon = meta?.icon ?? Minus;
                return (
                  <Card key={f.feature} padded className="hover-lift p-4">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-sm font-semibold text-ink-800">{f.feature}</p>
                        <p className="mt-0.5 text-lg font-bold text-ink-900">
                          {f.value}
                          {f.unit && <span className="ml-1 text-xs font-medium text-ink-400">{f.unit}</span>}
                        </p>
                      </div>
                      {meta && (
                        <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold ${meta.className}`}>
                          <Icon className="h-3 w-3" /> {meta.label}
                        </span>
                      )}
                    </div>
                    <div className="mt-3">
                      <div className="h-1.5 w-full overflow-hidden rounded-full bg-ink-100">
                        <div
                          className={cn(
                            "h-full rounded-full transition-all duration-700 ease-out",
                            f.direction === "increases_risk" ? "bg-clay-500" : f.direction === "decreases_risk" ? "bg-forest-600" : "bg-ink-400",
                          )}
                          style={{ width: `${Math.round(f.importance * 100)}%` }}
                        />
                      </div>
                      <p className="mt-1 text-xs text-ink-400">
                        {Math.round(f.importance * 100)}% of the total impact
                        {f.contribution !== undefined && ` · ${f.contribution >= 0 ? "+" : "−"}${Math.abs(f.contribution * 100).toFixed(1)} points`}
                      </p>
                    </div>
                    {f.explanation && <p className="mt-3 text-xs leading-relaxed text-ink-500">{f.explanation}</p>}
                    {(() => {
                      const reading = PLAIN_FACTORS[f.key ?? ""]?.reading?.(assessment.input_data, assessment.prediction.egfr ?? 0) ?? null;
                      const note = surprisingNote(f, reading);
                      return note && <p className="mt-2 rounded-lg bg-amber-50 p-2.5 text-xs leading-relaxed text-amber-800 dark:bg-amber-900/30 dark:text-amber-200">{note}</p>;
                    })()}
                  </Card>
                );
              })}
          </div>
        </>
      )}

      <Disclaimer />
    </div>
  );
}
