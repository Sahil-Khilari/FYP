import type { Assessment, AssessmentInput, InputSource, OCRExtractedField, Patient } from "../types";
import { assessor } from "../model/modelData";
import { completeInput } from "./validation";

// ============================================================================
// EXAMPLE CONTENT
// The profile below is placeholder account data. The example assessments are
// built-in example patients: their inputs are fixed, but their predictions are
// computed by the trained models (src/model), exactly like a new assessment.
// ============================================================================

export const SAMPLE_PATIENT: Patient = {
  name: "Jordan Avery",
  email: "jordan.avery@example.com",
  date_of_birth: "1978-05-22",
  gender: "female",
  created_at: "2025-01-14T09:00:00.000Z",
};

function exampleInput(overrides: Partial<AssessmentInput>): AssessmentInput {
  return completeInput({
    age: 47,
    gender: "female",
    weight: 68,
    height: 162,
    serumCreatinine: 1.1,
    bloodUrea: 18,
    albumin: 4.1,
    sodium: 139,
    potassium: 4.2,
    hemoglobin: 13.4,
    systolicBP: 122,
    diastolicBP: 79,
    diabetes: false,
    hypertension: false,
    cardiovascularDisease: false,
    pedalEdema: false,
    appetite: "good",
    anemia: false,
    ...overrides,
  });
}

export const DEMO_ASSESSMENT_ID = "demo-1";

const EXAMPLES: { id: string; source: InputSource; created_at: string; input: AssessmentInput }[] = [
  {
    id: DEMO_ASSESSMENT_ID,
    source: "manual",
    created_at: "2025-09-01T08:47:00.000Z",
    input: exampleInput({ serumCreatinine: 1.5, bloodUrea: 28, hemoglobin: 11.2, systolicBP: 138, diastolicBP: 88, hypertension: true, pedalEdema: true }),
  },
  {
    id: "demo-2",
    source: "ocr",
    created_at: "2025-06-18T14:32:00.000Z",
    input: exampleInput({ serumCreatinine: 1.3, bloodUrea: 22, hemoglobin: 12.1, systolicBP: 134, diastolicBP: 86, hypertension: true }),
  },
  {
    id: "demo-3",
    source: "manual",
    created_at: "2025-03-02T10:15:00.000Z",
    input: exampleInput({ serumCreatinine: 0.9, hemoglobin: 13.8, systolicBP: 118, diastolicBP: 76 }),
  },
];

export const EXAMPLE_ASSESSMENTS: Assessment[] = EXAMPLES.map(({ id, source, created_at, input }) => ({
  assessment_id: id,
  input_source: source,
  input_data: input,
  prediction: { assessment_id: id, ...assessor.assess(input) },
  created_at,
  is_example: true,
}));

/** Demographics used with values read from an uploaded report (the report reader is a demonstration). */
export const OCR_BASE_INPUT: Partial<AssessmentInput> = { age: 47, gender: "female", weight: 68, height: 162 };

export const SAMPLE_OCR_FIELDS: OCRExtractedField[] = [
  { key: "serumCreatinine", label: "Creatinine", value: 1.8, unit: "mg/dL", referenceRange: "0.6 - 1.3 mg/dL", confidence: 0.96, provenance: "ocr" },
  { key: "hemoglobin", label: "Hemoglobin", value: 11.2, unit: "g/dL", referenceRange: "12 - 17 g/dL", confidence: 0.91, provenance: "ocr" },
  { key: "bloodUrea", label: "Blood Urea", value: 54, unit: "mg/dL", referenceRange: "7 - 20 mg/dL", confidence: 0.89, provenance: "ocr" },
  { key: "systolicBP", label: "Systolic Blood Pressure", value: 138, unit: "mmHg", referenceRange: "90 - 120 mmHg", confidence: 0.97, provenance: "ocr_edited" },
  { key: "diastolicBP", label: "Diastolic Blood Pressure", value: 88, unit: "mmHg", referenceRange: "60 - 80 mmHg", confidence: 0.97, provenance: "ocr" },
];
