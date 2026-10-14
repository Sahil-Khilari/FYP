import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ClipboardCheck, ScanLine } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Alert } from "../../components/ui/Feedback";
import { MedicalInputField } from "../../components/medical/MedicalInputField";
import { FIELD_DEFINITIONS } from "../../data/clinicalReference";
import { completeInput, validateAssessmentInput, type FieldErrors } from "../../data/validation";
import { addAssessment } from "../../data/assessmentStore";
import { assessor } from "../../model/modelData";
import type { AssessmentInput } from "../../types";
import { paths } from "../../routes/paths";
import { generateId } from "../../utils/format";

const GROUPS: { key: "patient" | "kidney" | "clinical"; title: string; description: string }[] = [
  { key: "patient", title: "Patient Information", description: "Basic demographic details." },
  { key: "kidney", title: "Kidney Parameters", description: "Laboratory values used to assess kidney function." },
  { key: "clinical", title: "Clinical Parameters", description: "Blood pressure and relevant clinical history." },
];

// A complete example so the form can be run straight away; every value can be changed.
const PREFILLED: Partial<AssessmentInput> = {
  age: 52,
  gender: "female",
  weight: 70,
  height: 165,
  serumCreatinine: 1.9,
  bloodUrea: 30,
  albumin: 3.8,
  sodium: 138,
  potassium: 4.9,
  hemoglobin: 11.1,
  systolicBP: 142,
  diastolicBP: 90,
  diabetes: true,
  hypertension: true,
  cardiovascularDisease: false,
  pedalEdema: false,
  appetite: "good",
  anemia: false,
};

export function ManualEntryPage() {
  const [values, setValues] = useState<Partial<AssessmentInput>>(PREFILLED);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [runError, setRunError] = useState<string | null>(null);
  const navigate = useNavigate();

  function handleChange(key: keyof AssessmentInput, value: AssessmentInput[keyof AssessmentInput]) {
    setValues((prev) => ({ ...prev, [key]: value }));
    setErrors((prev) => ({ ...prev, [key]: undefined }));
  }

  function runAssessment() {
    const found = validateAssessmentInput(values);
    setErrors(found);
    setRunError(null);
    if (Object.keys(found).length > 0) return;
    try {
      const input = completeInput(values);
      const id = generateId("asmt");
      addAssessment({
        assessment_id: id,
        input_source: "manual",
        input_data: input,
        prediction: { assessment_id: id, ...assessor.assess(input) },
        created_at: new Date().toISOString(),
      });
      navigate(paths.prediction(id));
    } catch (e) {
      setRunError(e instanceof Error ? e.message : "The assessment could not be run.");
    }
  }

  const errorCount = Object.values(errors).filter(Boolean).length;

  return (
    <div className="mx-auto max-w-3xl space-y-6 pb-10">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">New Assessment</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Enter Your Medical Information</h1>
        <p className="mt-1 text-sm text-ink-500">
          Fields marked with * are required. Leave eGFR empty to calculate it from creatinine, age and sex. The form is filled with an
          example patient; change any value before running.
        </p>
      </div>

      {GROUPS.map((group) => (
        <Card key={group.key} className="rise-in">
          <CardHeader title={group.title} subtitle={group.description} />
          <div className="grid gap-5 sm:grid-cols-2">
            {FIELD_DEFINITIONS.filter((def) => def.group === group.key).map((def) => (
              <MedicalInputField
                key={def.key}
                def={def}
                value={values[def.key] ?? null}
                error={errors[def.key]}
                onChange={(value) => handleChange(def.key, value)}
              />
            ))}
          </div>
        </Card>
      ))}

      {errorCount > 0 && (
        <Alert title="Please check the highlighted fields">
          {errorCount} field{errorCount > 1 ? "s need" : " needs"} attention before the assessment can run.
        </Alert>
      )}
      {runError && <Alert title="The assessment could not be run">{runError}</Alert>}

      <div className="flex flex-col-reverse items-center gap-3 sm:flex-row sm:justify-between">
        <Link to={paths.uploadReport} className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-500 hover:text-ink-700">
          <ScanLine className="h-4 w-4" /> Upload Report Instead
        </Link>
        <Button size="lg" icon={<ClipboardCheck className="h-4 w-4" />} fullWidth className="sm:w-auto" onClick={runAssessment}>
          Run CKD Assessment
        </Button>
      </div>
    </div>
  );
}
