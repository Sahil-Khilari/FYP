import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ClipboardCheck, ScanLine, Wand2 } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Alert } from "../../components/ui/Feedback";
import { MedicalInputField } from "../../components/medical/MedicalInputField";
import { FIELD_DEFINITIONS } from "../../data/clinicalReference";
import { calculatedEgfr, completeInput, validateAssessmentInput, type FieldErrors } from "../../data/validation";
import { createAssessment } from "../../data/assessmentStore";
import { useUser } from "../../auth/session";
import { ApiError, errorMessage } from "../../api/client";
import type { AssessmentInput, User } from "../../types";
import { paths } from "../../routes/paths";
import { calculateAge, todayIso } from "../../utils/format";

const GROUPS: { key: "patient" | "kidney" | "clinical" | "other"; title: string; description: string }[] = [
  { key: "patient", title: "Patient Information", description: "Basic demographic details." },
  { key: "kidney", title: "Kidney Parameters", description: "Laboratory values used to assess kidney function." },
  { key: "clinical", title: "Clinical Parameters", description: "Blood pressure and relevant clinical history." },
  { key: "other", title: "Symptoms", description: "Saved with the assessment for your doctor; not used by the prediction models." },
];

// Example values (a made-up patient) for trying the form; every value can be changed.
const EXAMPLE_VALUES: Partial<AssessmentInput> = {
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
  anemia: true,
};

/** Age and sex from the user's profile (when given); yes/no questions start at "No". */
function fromProfile(user: User): Partial<AssessmentInput> {
  return {
    report_date: todayIso(),
    age: user.date_of_birth ? calculateAge(user.date_of_birth) : null,
    gender: user.gender,
    diabetes: false,
    hypertension: false,
    cardiovascularDisease: false,
    pedalEdema: false,
    anemia: false,
    appetite: "good",
  };
}

/** Scroll to and focus the first field with an error, in form order. */
function focusFirstError(errors: FieldErrors) {
  const first = FIELD_DEFINITIONS.find((d) => errors[d.key]);
  const el = first && document.getElementById(first.key);
  if (!el) return;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  (el.querySelector("button") ?? el).focus({ preventScroll: true });
}

export function ManualEntryPage() {
  const user = useUser();
  const [values, setValues] = useState<Partial<AssessmentInput>>(() => fromProfile(user));
  const [errors, setErrors] = useState<FieldErrors>({});
  const [runError, setRunError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  function handleChange(key: keyof AssessmentInput, value: AssessmentInput[keyof AssessmentInput]) {
    setValues((prev) => ({ ...prev, [key]: value }));
    setErrors((prev) => ({ ...prev, [key]: undefined }));
  }

  async function runAssessment() {
    const found = validateAssessmentInput(values);
    setErrors(found);
    setRunError(null);
    if (Object.keys(found).length > 0) return focusFirstError(found);
    setBusy(true);
    try {
      // The server runs the models (and the SHAP explanation) and saves the result.
      const saved = await createAssessment({ input_source: "manual", input_data: completeInput(values) });
      navigate(paths.prediction(saved.assessment_id));
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fields as FieldErrors);
        focusFirstError(e.fields as FieldErrors);
      }
      setRunError(errorMessage(e));
      setBusy(false);
    }
  }

  const errorCount = Object.values(errors).filter(Boolean).length;
  const egfr = calculatedEgfr(values);

  return (
    <div className="mx-auto max-w-3xl space-y-6 pb-10">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">New Assessment</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Enter Your Medical Information</h1>
        <p className="mt-1 text-sm text-ink-500">
          Fields marked with * are required. Leave eGFR empty to calculate it from creatinine, age and sex. Fill in as many of the other
          values as you have: the estimate is more reliable with more of them.
        </p>
        <Button
          variant="ghost"
          size="sm"
          className="mt-2 -ml-3"
          icon={<Wand2 className="h-4 w-4" />}
          onClick={() => {
            // Keep the user's own age and sex when the profile has them, and the report date.
            setValues((prev) => ({
              ...EXAMPLE_VALUES,
              report_date: prev.report_date ?? todayIso(),
              age: prev.age ?? EXAMPLE_VALUES.age,
              gender: prev.gender ?? EXAMPLE_VALUES.gender,
            }));
            setErrors({});
          }}
        >
          Fill with example values
        </Button>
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
                calculated={def.key === "egfr" ? egfr : undefined}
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
        <Button size="lg" icon={<ClipboardCheck className="h-4 w-4" />} fullWidth className="sm:w-auto" onClick={() => void runAssessment()} loading={busy} disabled={busy}>
          {busy ? "Calculating…" : "Run CKD Assessment"}
        </Button>
      </div>
    </div>
  );
}
