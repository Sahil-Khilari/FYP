import { useParams } from "react-router-dom";
import { Activity, AlertTriangle, BrainCircuit, HeartHandshake } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Accordion, AccordionItem } from "../../components/ui/Accordion";
import { AssessmentTabs } from "../../components/medical/AssessmentTabs";
import { Disclaimer } from "../../components/medical/Disclaimer";
import { AssessmentMissing, MissingInputsNote } from "../../components/medical/ModelCards";
import { useAssessment } from "../../data/assessmentStore";
import { RISK_EVENT } from "../../data/riskText";
import { stageDescription } from "../../data/clinicalReference";

export function ExplanationPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const assessment = useAssessment(assessmentId);
  if (!assessment) return <AssessmentMissing />;

  const { prediction } = assessment;
  const description = stageDescription(prediction.stage);
  const importantFindings = (prediction.feature_importance ?? [])
    .filter((f) => f.direction === "increases_risk")
    .sort((a, b) => b.importance - a.importance);
  const risk = prediction.risk;

  return (
    <div className="space-y-6">
      <AssessmentTabs assessmentId={assessment.assessment_id} />

      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Explanation</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Why was Stage {prediction.stage} predicted?</h1>
      </div>

      <MissingInputsNote prediction={prediction} />

      <Card className="rise-in">
        <CardHeader title="Kidney Function" subtitle="How the stage is determined." />
        <div className="flex items-start gap-3 rounded-lg bg-forest-50/60 p-4 text-sm leading-relaxed text-ink-700">
          <Activity className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
          <p>
            The stage follows the KDIGO guideline, which grades kidney function by eGFR. An eGFR of{" "}
            <strong>{prediction.egfr ?? "an unrecorded value"}</strong> mL/min/1.73m²
            {prediction.egfr_source === "calculated" && (
              <>
                {" "}(calculated from a creatinine of <strong>{prediction.creatinine}</strong> mg/dL, age and sex with the CKD-EPI 2021
                equation)
              </>
            )}{" "}
            places kidney function in Stage {prediction.stage}: {description.description.toLowerCase()}
          </p>
        </div>
        {prediction.stage_model && prediction.confidence !== undefined && (
          <div className="mt-3 flex items-start gap-3 rounded-lg bg-ink-50 p-4 text-sm leading-relaxed text-ink-700">
            <BrainCircuit className="mt-0.5 h-4 w-4 shrink-0 text-ink-500" />
            <p>
              As an independent check, a ReLU neural network that never sees creatinine or eGFR estimated the severity from the
              other values. It gives <strong>{Math.round(prediction.confidence * 100)}%</strong> probability to the severity group
              of this stage.
            </p>
          </div>
        )}
      </Card>

      {risk && (
        <Card className="rise-in">
          <CardHeader
            title="Important Findings"
            subtitle={`Values that raise the estimated 1-year ${RISK_EVENT[risk.task]} risk for this assessment.`}
          />
          {importantFindings.length > 0 ? (
            <ul className="space-y-2.5">
              {importantFindings.map((f) => (
                <li key={f.feature} className="flex items-start gap-2.5 text-sm text-ink-700">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-clay-500" />
                  <span>
                    <strong>{f.feature}</strong> ({f.value}
                    {f.unit ? ` ${f.unit}` : ""}) — {f.explanation}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-ink-500">None of the entered values raised the estimated risk for this assessment.</p>
          )}
        </Card>
      )}

      <Card className="rise-in">
        <CardHeader title="What This Means" />
        <div className="flex items-start gap-3 rounded-lg bg-clay-50/60 p-4 text-sm leading-relaxed text-ink-700">
          <HeartHandshake className="mt-0.5 h-4 w-4 shrink-0 text-clay-600" />
          <p>
            This result suggests kidney function at a level consistent with Stage {prediction.stage} chronic kidney disease. It is a
            model-generated estimate based on the values provided — it is not a diagnosis. CKD is diagnosed only when reduced
            function or kidney damage lasts at least three months, which a single set of results cannot show. A healthcare
            professional can interpret this result alongside the full medical history.
          </p>
        </div>
      </Card>

      <Card className="rise-in">
        <CardHeader title={`Learn about CKD Stage ${prediction.stage}`} />
        <Accordion>
          <AccordionItem title="What is CKD?" defaultOpen>
            Chronic Kidney Disease (CKD) is a condition in which the kidneys are damaged and gradually lose their ability to filter
            waste and excess fluid from the blood. It is classified into five stages based on estimated glomerular filtration rate
            (eGFR).
          </AccordionItem>
          <AccordionItem title="What does this stage mean?">{description.description}</AccordionItem>
          <AccordionItem title="How were the contributing factors calculated?">
            For each value entered, the 1-year risk was recalculated with that value removed (or, for yes/no answers, with the
            answer reversed). The change in risk is that value&apos;s contribution for this assessment. See the Risk Factors page for
            the full breakdown.
          </AccordionItem>
          <AccordionItem title="What factors can affect kidney health?">
            Diabetes, high blood pressure, cardiovascular disease, family history, certain medications, and lifestyle factors such
            as diet, hydration, and smoking can all influence kidney function over time.
          </AccordionItem>
          <AccordionItem title="What should be discussed with a healthcare professional?">
            Share this assessment, the full lab report, and any symptoms with a doctor. They can confirm findings with additional
            testing and recommend a plan tailored to the patient&apos;s health history.
          </AccordionItem>
        </Accordion>
      </Card>

      <Disclaimer />
    </div>
  );
}
