import { useParams } from "react-router-dom";
import { Activity, AlertTriangle, BrainCircuit, HeartHandshake } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Accordion, AccordionItem } from "../../components/ui/Accordion";
import { AssessmentTabs } from "../../components/medical/AssessmentTabs";
import { Disclaimer } from "../../components/medical/Disclaimer";
import { AssessmentMissing, MissingInputsNote } from "../../components/medical/ModelCards";
import { useAssessment } from "../../data/assessmentStore";
import { RISK_EVENT } from "../../data/riskText";
import { stageGroup } from "../../data/clinicalReference";

export function ExplanationPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const assessment = useAssessment(assessmentId);
  if (!assessment) return <AssessmentMissing />;

  const { prediction } = assessment;
  const group = stageGroup(prediction.stage);
  const importantFindings = (prediction.feature_importance ?? [])
    .filter((f) => f.direction === "increases_risk")
    .sort((a, b) => b.importance - a.importance);
  const risk = prediction.risk;

  return (
    <div className="space-y-6">
      <AssessmentTabs assessmentId={assessment.assessment_id} />

      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Explanation</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">How your result was worked out</h1>
      </div>

      <MissingInputsNote prediction={prediction} />

      <Card className="rise-in">
        <CardHeader title="Kidney Function" subtitle="How the stage is determined." />
        <div className="flex items-start gap-3 rounded-lg bg-forest-50/60 p-4 text-sm leading-relaxed text-ink-700">
          <Activity className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
          <p>
            The stage follows the KDIGO guideline, which grades kidney function by eGFR, grouped into three stages: mild (G1–G2),
            moderate (G3) and severe (G4–G5). An eGFR of{" "}
            <strong>{prediction.egfr ?? "an unrecorded value"}</strong> mL/min/1.73m²
            {prediction.egfr_source === "calculated" && (
              <>
                {" "}(calculated from a creatinine of <strong>{prediction.creatinine}</strong> mg/dL, age and sex with the CKD-EPI 2021
                equation)
              </>
            )}{" "}
            places kidney function in the <strong>{group.name.toLowerCase()}</strong> stage ({group.categories}, {group.egfrRange}):{" "}
            {group.description.charAt(0).toLowerCase() + group.description.slice(1)}
          </p>
        </div>
        {prediction.stage_model && prediction.confidence !== undefined && (
          <div className="mt-3 flex items-start gap-3 rounded-lg bg-ink-50 p-4 text-sm leading-relaxed text-ink-700">
            <BrainCircuit className="mt-0.5 h-4 w-4 shrink-0 text-ink-500" />
            <p>
              As a check, a second ReLU neural network, trained to predict the stage from creatinine, age, sex and the other
              values (not eGFR), estimated the stage from the
              other values. It gives <strong>{Math.round(prediction.confidence * 100)}%</strong> probability to the{" "}
              {group.name.toLowerCase()} stage.
            </p>
          </div>
        )}
      </Card>

      {risk && (
        <Card className="rise-in">
          <CardHeader
            title="What drives your 1-year risk"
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
            This result suggests kidney function at a level consistent with the {group.name.toLowerCase()} stage of chronic kidney
            disease. It is a
            model-generated estimate based on the values provided — it is not a diagnosis. CKD is diagnosed only when reduced
            function or kidney damage lasts at least three months, which a single set of results cannot show. A healthcare
            professional can interpret this result alongside the full medical history.
          </p>
        </div>
      </Card>

      <Card className="rise-in">
        <CardHeader title={`Learn about the ${group.name.toLowerCase()} stage`} />
        <Accordion>
          <AccordionItem title="What is CKD?" defaultOpen>
            Chronic Kidney Disease (CKD) is a condition in which the kidneys are damaged and gradually lose their ability to filter
            waste and excess fluid from the blood. Doctors grade it by estimated glomerular filtration rate (eGFR) into categories
            G1 to G5; this tool groups them into three stages: mild (G1–G2, eGFR 60 or more), moderate (G3, eGFR 30–59) and
            severe (G4–G5, eGFR below 30), the same three groups the stage model was trained on.
          </AccordionItem>
          <AccordionItem title="What does this stage mean?">{group.description}</AccordionItem>
          <AccordionItem title="How were the contributing factors calculated?">
            With SHAP (exact Shapley values). The model is run on every combination of this assessment&apos;s values and those of
            a typical patient it learned from; each value&apos;s contribution is its average effect on the 1-year risk across all of
            them, and the contributions add up exactly to the difference between the two risks. See Risk Factors for the full
            breakdown, and Understand My Results for a plain-language version.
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
