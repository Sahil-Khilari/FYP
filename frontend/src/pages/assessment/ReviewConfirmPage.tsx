import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CheckCircle2, Pencil, ShieldQuestion, X } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { TextInput } from "../../components/ui/FormField";
import { ProvenanceBadge } from "../../components/medical/RiskBadge";
import { Alert } from "../../components/ui/Feedback";
import { OCR_BASE_INPUT, SAMPLE_OCR_FIELDS } from "../../data/sampleContent";
import { completeInput, validateAssessmentInput } from "../../data/validation";
import { addAssessment } from "../../data/assessmentStore";
import { assessor } from "../../model/modelData";
import { FIELD_DEFINITIONS } from "../../data/clinicalReference";
import type { AssessmentInput, FieldProvenance } from "../../types";
import { generateId } from "../../utils/format";
import { paths } from "../../routes/paths";

export function ReviewConfirmPage() {
  const [fields, setFields] = useState(SAMPLE_OCR_FIELDS);
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  function confirmAndPredict() {
    setError(null);
    const values: Partial<AssessmentInput> = { ...OCR_BASE_INPUT };
    const provenance: Partial<Record<keyof AssessmentInput, FieldProvenance>> = {};
    for (const f of fields) {
      const n = typeof f.value === "number" ? f.value : Number(String(f.value).trim());
      if (String(f.value).trim() === "" || Number.isNaN(n)) {
        setError(`${f.label} must be a number.`);
        return;
      }
      (values as Record<string, unknown>)[f.key] = n;
      provenance[f.key] = f.provenance;
    }
    const problems = validateAssessmentInput(values);
    const first = Object.entries(problems)[0];
    if (first) {
      const label = FIELD_DEFINITIONS.find((d) => d.key === first[0])?.label ?? first[0];
      setError(`${label}: ${first[1]}`);
      return;
    }
    try {
      const input = completeInput(values);
      const id = generateId("asmt");
      addAssessment({
        assessment_id: id,
        input_source: "ocr",
        input_data: input,
        field_provenance: provenance,
        prediction: { assessment_id: id, ...assessor.assess(input) },
        created_at: new Date().toISOString(),
      });
      navigate(paths.prediction(id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "The assessment could not be run.");
    }
  }

  function updateValue(key: string, value: string) {
    setFields((prev) => prev.map((f) => (f.key === key ? { ...f, value, provenance: "ocr_edited" } : f)));
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 pb-10">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">New Assessment</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Confirm Your Assessment Data</h1>
        <p className="mt-1 text-sm text-ink-500">
          Please verify that these values match your medical report. Incorrect values can affect the model&apos;s prediction.
        </p>
      </div>

      <Alert tone="info" title="Demonstration">
        Report reading is shown with example extracted values. Age 47, female, weight 68 kg and height 162 cm are used as the
        patient details. Edit any value, then confirm to run the real models on it.
      </Alert>

      <Card padded={false} className="rise-in">
        <div className="border-b border-ink-100 px-5 py-4 sm:px-6">
          <CardHeader title="Extracted Parameters" subtitle="Review each value. Edit anything that looks incorrect." />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-xs font-semibold uppercase tracking-wide text-ink-400">
                <th className="px-5 py-3 sm:px-6">Parameter</th>
                <th className="px-3 py-3">Value</th>
                <th className="px-3 py-3">Unit</th>
                <th className="px-3 py-3">Reference Range</th>
                <th className="px-3 py-3">OCR Confidence</th>
                <th className="px-3 py-3">Source</th>
                <th className="px-3 py-3 text-right sm:pr-6">Edit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ink-100">
              {fields.map((f) => {
                const isEditing = editingKey === f.key;
                return (
                  <tr key={f.key}>
                    <td className="px-5 py-3 font-medium text-ink-700 sm:px-6">{f.label}</td>
                    <td className="px-3 py-3">
                      {isEditing ? (
                        <TextInput
                          autoFocus
                          value={String(f.value)}
                          onChange={(e) => updateValue(f.key, e.target.value)}
                          className="max-w-[120px]"
                        />
                      ) : (
                        <span className="font-medium text-ink-800">{String(f.value)}</span>
                      )}
                    </td>
                    <td className="px-3 py-3 text-ink-500">{f.unit || "--"}</td>
                    <td className="px-3 py-3 text-ink-500">{f.referenceRange ?? "--"}</td>
                    <td className="px-3 py-3 text-ink-500">{Math.round(f.confidence * 100)}%</td>
                    <td className="px-3 py-3">
                      <ProvenanceBadge provenance={f.provenance} />
                    </td>
                    <td className="px-3 py-3 text-right sm:pr-6">
                      <button
                        onClick={() => setEditingKey(isEditing ? null : f.key)}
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
      </Card>

      <Card className="rise-in flex flex-col items-start gap-3 bg-ink-50 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-2.5 text-sm text-ink-600">
          <ShieldQuestion className="mt-0.5 h-4 w-4 shrink-0 text-ink-400" />
          <p>Confirming saves a new assessment in this browser and runs the CKD prediction models on these values.</p>
        </div>
        <div className="flex w-full shrink-0 gap-2 sm:w-auto">
          <Link to={paths.uploadReport} className="flex-1 sm:flex-none">
            <Button variant="outline" fullWidth>
              Edit Values
            </Button>
          </Link>
          <Button icon={<CheckCircle2 className="h-4 w-4" />} fullWidth className="flex-1 sm:flex-none" onClick={confirmAndPredict}>
            Confirm &amp; Predict
          </Button>
        </div>
      </Card>

      {error && <Alert title="The assessment could not be run">{error}</Alert>}
    </div>
  );
}
