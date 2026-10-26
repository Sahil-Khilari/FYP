import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { CheckCircle2, Pencil, ShieldQuestion, X } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Select, TextInput, ToggleGroup } from "../../components/ui/FormField";
import { ProvenanceBadge } from "../../components/medical/RiskBadge";
import { Alert } from "../../components/ui/Feedback";
import { clearDraft, loadDraft } from "../../data/reportDraft";
import { calculatedEgfr, completeInput, validateAssessmentInput } from "../../data/validation";
import { createAssessment } from "../../data/assessmentStore";
import { useUser } from "../../auth/session";
import { errorMessage } from "../../api/client";
import { FIELD_DEFINITIONS } from "../../data/clinicalReference";
import type { AssessmentInput, ConditionKey, FieldProvenance, Gender, OCRExtractedField } from "../../types";
import { calculateAge, todayIso } from "../../utils/format";
import { paths } from "../../routes/paths";

type Row = Omit<OCRExtractedField, "value"> & { value: string };

const CONDITIONS: ConditionKey[] = ["hypertension", "diabetes", "cardiovascularDisease"];

/** The extracted values as editable rows, plus empty rows for serum creatinine and eGFR when they were not found. */
function initialRows(fields: OCRExtractedField[]): Row[] {
  const rows: Row[] = fields.map((f) => ({ ...f, value: String(f.value ?? "") }));
  if (!rows.some((r) => r.key === "egfr")) {
    rows.unshift({ key: "egfr", label: "eGFR", value: "", unit: "mL/min/1.73m²", referenceRange: "> 90 mL/min/1.73m²", confidence: 0, provenance: "manual" });
  }
  if (!rows.some((r) => r.key === "serumCreatinine")) {
    rows.unshift({ key: "serumCreatinine", label: "Serum Creatinine", value: "", unit: "mg/dL", referenceRange: "0.6 - 1.3 mg/dL", confidence: 0, provenance: "manual" });
  }
  return rows;
}

export function ReviewConfirmPage() {
  const user = useUser();
  const [draft] = useState(loadDraft);
  const patient = draft?.extraction.patient ?? {};
  const [rows, setRows] = useState<Row[]>(() => initialRows(draft?.extraction.fields ?? []));
  const [age, setAge] = useState(String(patient.age ?? (user.date_of_birth ? calculateAge(user.date_of_birth) : "")));
  const [gender, setGender] = useState<Gender | "">(patient.gender ?? user.gender ?? "");
  const [reportDate, setReportDate] = useState(todayIso);
  // Read from the report's clinical history when it mentions them; otherwise the user answers.
  const [conditions, setConditions] = useState<Record<ConditionKey, boolean | null>>(() => ({
    hypertension: patient.hypertension ?? null,
    diabetes: patient.diabetes ?? null,
    cardiovascularDisease: patient.cardiovascularDisease ?? null,
  }));
  const [editingKey, setEditingKey] = useState<string | null>(() => (rows.find((r) => r.value === "" && r.key !== "egfr")?.key ?? null));
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  if (!draft) return <Navigate to={paths.uploadReport} replace />;

  const creatinineText = rows.find((r) => r.key === "serumCreatinine")?.value.trim().replace(",", ".") ?? "";
  const egfr = calculatedEgfr({
    serumCreatinine: creatinineText === "" ? null : Number(creatinineText),
    age: age.trim() === "" ? null : Number(age),
    gender: gender || null,
  });

  async function confirmAndPredict() {
    setError(null);
    const unanswered = CONDITIONS.find((k) => conditions[k] === null);
    if (unanswered) {
      const label = FIELD_DEFINITIONS.find((d) => d.key === unanswered)?.label ?? unanswered;
      return setError(`${label}: answer Yes or No under Medical Conditions.`);
    }
    const values: Partial<AssessmentInput> = {
      report_date: reportDate || null,
      age: age.trim() === "" ? null : Number(age),
      gender: gender || null,
      weight: patient.weight ?? null,
      height: patient.height ?? null,
      ...conditions,
    };
    const provenance: Partial<Record<keyof AssessmentInput, FieldProvenance>> = {
      age: patient.age !== undefined && Number(age) === patient.age ? "ocr" : "manual",
      gender: patient.gender !== undefined && gender === patient.gender ? "ocr" : "manual",
    };
    for (const k of CONDITIONS) {
      provenance[k] = patient[k] === undefined ? "manual" : conditions[k] === patient[k] ? "ocr" : "ocr_edited";
    }
    for (const r of rows) {
      if (r.value.trim() === "") continue;
      const n = Number(r.value.trim().replace(",", "."));
      if (Number.isNaN(n)) return setError(`${r.label} must be a number.`);
      (values as Record<string, unknown>)[r.key] = n;
      provenance[r.key] = r.provenance;
    }
    if (patient.weight !== undefined) provenance.weight = "ocr";
    if (patient.height !== undefined) provenance.height = "ocr";
    const problems = validateAssessmentInput(values);
    const first = Object.entries(problems)[0];
    if (first) {
      const label = FIELD_DEFINITIONS.find((d) => d.key === first[0])?.label ?? first[0];
      return setError(`${label}: ${first[1]}`);
    }
    setBusy(true);
    try {
      const saved = await createAssessment({ input_source: "ocr", input_data: completeInput(values), field_provenance: provenance });
      clearDraft();
      navigate(paths.prediction(saved.assessment_id));
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  function updateValue(key: string, value: string) {
    setRows((prev) => prev.map((r) => (r.key === key ? { ...r, value, provenance: r.provenance === "manual" ? "manual" : "ocr_edited" } : r)));
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 pb-10">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">New Assessment</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Confirm Your Assessment Data</h1>
        <p className="mt-1 text-sm text-ink-500">
          Values read from <strong>{draft.fileName}</strong>
          {draft.extraction.method === "pdf-text" ? " (text of the PDF)" : " (optical character recognition)"}. Check each one against
          your report; incorrect values change the result.
        </p>
      </div>

      {draft.extraction.warnings.map((w) => (
        <Alert key={w} tone="warning">
          {w}
        </Alert>
      ))}

      <Card className="rise-in">
        <CardHeader
          title="Patient Details"
          subtitle={patient.age !== undefined || patient.gender !== undefined ? "Read from the report where available, otherwise from your profile." : "From your profile; change them if needed."}
        />
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="report_date">
              Report date <span className="text-clay-600">*</span>
            </label>
            <TextInput id="report_date" type="date" max={todayIso()} value={reportDate} onChange={(e) => setReportDate(e.target.value)} />
            <p className="mt-1 text-xs text-ink-400">Date of the blood test on the report.</p>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="age">
              Age (years) <span className="text-clay-600">*</span>
            </label>
            <TextInput id="age" inputMode="numeric" value={age} onChange={(e) => setAge(e.target.value)} />
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="gender">
              Sex <span className="text-clay-600">*</span>
            </label>
            <Select id="gender" value={gender} onChange={(e) => setGender(e.target.value as Gender | "")}>
              <option value="">Select…</option>
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
              <option value="prefer_not_to_say">Prefer not to say</option>
            </Select>
          </div>
        </div>
      </Card>

      <Card className="rise-in">
        <CardHeader
          title="Medical Conditions"
          subtitle={
            CONDITIONS.some((k) => patient[k] !== undefined)
              ? "Read from the clinical history on the report where it mentions them. Answer the rest."
              : "Your report does not mention these. Answer each one; they are used by the models."
          }
        />
        <div className="grid gap-4 sm:grid-cols-3">
          {CONDITIONS.map((k) => {
            const def = FIELD_DEFINITIONS.find((d) => d.key === k);
            return (
              <div key={k}>
                <p className="mb-1.5 text-sm font-medium text-ink-700">
                  {def?.label ?? k} <span className="text-clay-600">*</span>
                </p>
                <ToggleGroup id={k} label={def?.label} value={conditions[k]} onChange={(v) => setConditions((prev) => ({ ...prev, [k]: v }))} />
                <p className="mt-1 text-xs text-ink-400">{patient[k] !== undefined ? "From the report" : "Not on the report"}</p>
              </div>
            );
          })}
        </div>
      </Card>

      <Card padded={false} className="rise-in">
        <div className="border-b border-ink-100 px-5 py-4 sm:px-6">
          <CardHeader title="Extracted Parameters" subtitle="Review each value. Edit anything that does not match your report." />
        </div>
        <div>
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-xs font-semibold uppercase tracking-wide text-ink-400">
                <th className="px-4 py-3 sm:px-6">Parameter</th>
                <th className="px-2 py-3 sm:px-3">Value</th>
                <th className="hidden px-3 py-3 md:table-cell">Reference Range</th>
                <th className="hidden px-3 py-3 lg:table-cell">Confidence</th>
                <th className="hidden px-3 py-3 sm:table-cell">Source</th>
                <th className="px-2 py-3 text-right sm:px-3 sm:pr-6">Edit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ink-100">
              {rows.map((r) => {
                const isEditing = editingKey === r.key;
                return (
                  <tr key={r.key} className="align-top">
                    <td className="max-w-0 px-4 py-3 sm:px-6">
                      <p className="font-medium text-ink-700">
                        {r.label}
                        {r.key === "serumCreatinine" && <span className="text-clay-600"> *</span>}
                      </p>
                      {r.source_text && <p className="mt-0.5 truncate text-xs text-ink-400" title={r.source_text}>&ldquo;{r.source_text}&rdquo;</p>}
                      {r.note && <p className="mt-0.5 text-xs text-forest-700">{r.note}</p>}
                    </td>
                    <td className="px-2 py-3 sm:px-3">
                      {isEditing ? (
                        <TextInput
                          autoFocus
                          aria-label={r.label}
                          inputMode="decimal"
                          value={r.value}
                          placeholder="Enter value"
                          onChange={(e) => updateValue(r.key, e.target.value)}
                          className="w-24"
                        />
                      ) : r.key === "egfr" && r.value === "" ? (
                        egfr !== null ? (
                          <span className="whitespace-nowrap font-medium text-forest-700" title="Calculated from creatinine, age and sex (CKD-EPI 2021)">
                            {egfr} <span className="text-xs font-normal">(calc.)</span>
                          </span>
                        ) : (
                          <span className="text-xs text-ink-400">Needs creatinine</span>
                        )
                      ) : (
                        <span className="font-medium text-ink-800">{r.value || "—"}</span>
                      )}
                      {r.unit && <p className="mt-0.5 text-xs text-ink-400">{r.unit}</p>}
                    </td>
                    <td className="hidden px-3 py-3 text-ink-500 md:table-cell">{r.referenceRange ?? "--"}</td>
                    <td className="hidden px-3 py-3 text-ink-500 lg:table-cell">{r.provenance === "manual" ? "—" : `${Math.round(r.confidence * 100)}%`}</td>
                    <td className="hidden px-3 py-3 sm:table-cell">
                      <ProvenanceBadge provenance={r.provenance} />
                    </td>
                    <td className="px-2 py-3 text-right sm:px-3 sm:pr-6">
                      <button
                        onClick={() => setEditingKey(isEditing ? null : r.key)}
                        className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-forest-600 hover:bg-forest-50"
                      >
                        {isEditing ? <X className="h-3.5 w-3.5" /> : <Pencil className="h-3.5 w-3.5" />}
                        {isEditing ? "Done" : "Edit"}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="border-t border-ink-100 px-5 py-3 text-xs text-ink-400 sm:px-6">
          Missing a value from your report? Use{" "}
          <Link to={paths.manualEntry} className="font-medium text-forest-600 hover:text-forest-700">
            manual entry
          </Link>{" "}
          to type everything in yourself.
        </p>
      </Card>

      <Card className="rise-in flex flex-col items-start gap-3 bg-ink-50 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-2.5 text-sm text-ink-600">
          <ShieldQuestion className="mt-0.5 h-4 w-4 shrink-0 text-ink-400" />
          <p>Confirming runs the CKD prediction models on these values and saves the assessment to your account.</p>
        </div>
        <div className="flex w-full shrink-0 gap-2 sm:w-auto">
          <Link to={paths.uploadReport} className="flex-1 sm:flex-none">
            <Button variant="outline" fullWidth>
              Upload Another
            </Button>
          </Link>
          <Button icon={<CheckCircle2 className="h-4 w-4" />} className="flex-1 whitespace-nowrap sm:flex-none" onClick={() => void confirmAndPredict()} loading={busy} disabled={busy}>
            {busy ? "Calculating…" : <>Confirm &amp; Predict</>}
          </Button>
        </div>
      </Card>

      {error && <Alert title="The assessment could not be run">{error}</Alert>}
    </div>
  );
}
