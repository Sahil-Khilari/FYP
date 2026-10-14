import type { AssessmentInput, CKDStage, RiskLevel } from "../types";

// Reference/normal ranges and metadata for every clinical field. Centralized
// here so the manual-entry form, OCR review table, and explanation pages
// all describe each parameter identically.

export type FieldKey = keyof AssessmentInput;

export interface FieldDefinition {
  key: FieldKey;
  label: string;
  unit: string;
  group: "patient" | "kidney" | "clinical";
  type: "number" | "select" | "boolean";
  options?: { value: string; label: string }[];
  referenceRange?: string;
  tooltip: string;
  min?: number;
  max?: number;
  step?: number;
  required?: boolean;
}

export const FIELD_DEFINITIONS: FieldDefinition[] = [
  // Patient information
  {
    key: "age",
    label: "Age",
    unit: "years",
    group: "patient",
    type: "number",
    tooltip: "Patient age in completed years.",
    min: 0,
    max: 120,
    required: true,
  },
  {
    key: "gender",
    label: "Gender",
    unit: "",
    group: "patient",
    type: "select",
    options: [
      { value: "male", label: "Male" },
      { value: "female", label: "Female" },
      { value: "other", label: "Other" },
      { value: "prefer_not_to_say", label: "Prefer not to say" },
    ],
    tooltip: "Biological sex is used by the model to interpret certain reference ranges.",
    required: true,
  },
  {
    key: "weight",
    label: "Weight",
    unit: "kg",
    group: "patient",
    type: "number",
    tooltip: "Current body weight in kilograms.",
    min: 1,
    max: 400,
  },
  {
    key: "height",
    label: "Height",
    unit: "cm",
    group: "patient",
    type: "number",
    tooltip: "Height in centimeters.",
    min: 30,
    max: 250,
  },

  // Kidney parameters
  {
    key: "serumCreatinine",
    label: "Serum Creatinine",
    unit: "mg/dL",
    group: "kidney",
    type: "number",
    referenceRange: "0.6 - 1.3 mg/dL",
    tooltip: "A waste product filtered by the kidneys; elevated levels suggest reduced kidney function.",
    min: 0,
    max: 30,
    step: 0.1,
    required: true,
  },
  {
    key: "egfr",
    label: "eGFR",
    unit: "mL/min/1.73m²",
    group: "kidney",
    type: "number",
    referenceRange: "> 90 mL/min/1.73m²",
    tooltip:
      "Estimated Glomerular Filtration Rate — the primary measure used to stage CKD. Leave empty to calculate it from creatinine, age and sex with the CKD-EPI 2021 equation.",
    min: 0,
    max: 200,
  },
  {
    key: "bloodUrea",
    label: "Blood Urea",
    unit: "mg/dL",
    group: "kidney",
    type: "number",
    referenceRange: "7 - 20 mg/dL",
    tooltip: "Blood urea nitrogen (BUN), another marker of kidney filtration. If only Urea is entered, BUN is taken as urea ÷ 2.14.",
    min: 0,
    max: 300,
  },
  {
    key: "urea",
    label: "Urea",
    unit: "mg/dL",
    group: "kidney",
    type: "number",
    referenceRange: "15 - 45 mg/dL",
    tooltip: "Byproduct of protein metabolism cleared by the kidneys.",
    min: 0,
    max: 300,
  },
  {
    key: "albumin",
    label: "Albumin",
    unit: "g/dL",
    group: "kidney",
    type: "number",
    referenceRange: "3.4 - 5.4 g/dL",
    tooltip: "Protein level; low albumin or albumin in urine can indicate kidney damage.",
    min: 0,
    max: 10,
    step: 0.1,
  },
  {
    key: "sodium",
    label: "Sodium",
    unit: "mEq/L",
    group: "kidney",
    type: "number",
    referenceRange: "135 - 145 mEq/L",
    tooltip: "Electrolyte balance regulated in part by the kidneys.",
    min: 100,
    max: 180,
  },
  {
    key: "potassium",
    label: "Potassium",
    unit: "mEq/L",
    group: "kidney",
    type: "number",
    referenceRange: "3.5 - 5.0 mEq/L",
    tooltip: "Electrolyte that can build up to dangerous levels when kidney function declines.",
    min: 1,
    max: 10,
    step: 0.1,
  },
  {
    key: "hemoglobin",
    label: "Hemoglobin",
    unit: "g/dL",
    group: "kidney",
    type: "number",
    referenceRange: "12 - 17 g/dL",
    tooltip: "Low hemoglobin (anemia) is common as kidney function declines.",
    min: 0,
    max: 25,
    step: 0.1,
  },

  // Clinical parameters
  {
    key: "systolicBP",
    label: "Systolic Blood Pressure",
    unit: "mmHg",
    group: "clinical",
    type: "number",
    referenceRange: "90 - 120 mmHg",
    tooltip: "Top number of a blood pressure reading. High blood pressure accelerates kidney damage.",
    min: 50,
    max: 260,
    required: true,
  },
  {
    key: "diastolicBP",
    label: "Diastolic Blood Pressure",
    unit: "mmHg",
    group: "clinical",
    type: "number",
    referenceRange: "60 - 80 mmHg",
    tooltip: "Bottom number of a blood pressure reading.",
    min: 30,
    max: 160,
  },
  {
    key: "diabetes",
    label: "Diabetes",
    unit: "",
    group: "clinical",
    type: "boolean",
    tooltip: "Diabetes mellitus is a leading cause of chronic kidney disease.",
  },
  {
    key: "hypertension",
    label: "Hypertension",
    unit: "",
    group: "clinical",
    type: "boolean",
    tooltip: "History of high blood pressure diagnosis.",
  },
  {
    key: "cardiovascularDisease",
    label: "Cardiovascular Disease",
    unit: "",
    group: "clinical",
    type: "boolean",
    tooltip: "History of heart or blood vessel disease.",
  },
  {
    key: "pedalEdema",
    label: "Pedal Edema",
    unit: "",
    group: "clinical",
    type: "boolean",
    tooltip: "Swelling in the feet/ankles, which can indicate fluid retention from reduced kidney function.",
  },
  {
    key: "appetite",
    label: "Appetite",
    unit: "",
    group: "clinical",
    type: "select",
    options: [
      { value: "good", label: "Good" },
      { value: "poor", label: "Poor" },
    ],
    tooltip: "Poor appetite can be associated with declining kidney function.",
  },
  {
    key: "anemia",
    label: "Anemia",
    unit: "",
    group: "clinical",
    type: "boolean",
    tooltip: "Diagnosed anemia, frequently associated with CKD.",
  },
];

export const REQUIRED_FIELDS: FieldKey[] = FIELD_DEFINITIONS.filter((f) => f.required).map((f) => f.key);

export const STAGE_DESCRIPTIONS: Record<CKDStage, { title: string; description: string }> = {
  1: { title: "Stage 1", description: "Kidney damage with normal kidney function." },
  2: { title: "Stage 2", description: "Kidney damage with mild loss of kidney function." },
  3: { title: "Stage 3", description: "Moderate decrease in kidney function." },
  4: { title: "Stage 4", description: "Severe decrease in kidney function." },
  5: { title: "Stage 5", description: "Kidney failure." },
};

export function stageDescription(stage: CKDStage) {
  return STAGE_DESCRIPTIONS[stage];
}

export const RISK_LEVEL_LABEL: Record<RiskLevel, string> = {
  low: "Low",
  moderate: "Moderate",
  high: "High",
  very_high: "Very High",
};

export interface StageRecommendation {
  monitoring: string;
  action: string;
  checklist: string[];
}

export const STAGE_RECOMMENDATIONS: Record<CKDStage, StageRecommendation> = {
  1: {
    monitoring: "Recheck kidney function annually.",
    action: "Routine monitoring — no specialist referral typically needed at this stage.",
    checklist: [
      "Keep blood pressure under 130/80 mmHg",
      "Manage blood sugar if diabetic",
      "Maintain a healthy weight and stay active",
      "Avoid regular use of NSAIDs (e.g. ibuprofen) where possible",
    ],
  },
  2: {
    monitoring: "Recheck kidney function in 12 months.",
    action: "Routine monitoring — discuss cardiovascular risk factors with your doctor.",
    checklist: [
      "Continue blood pressure and blood sugar control",
      "Review cholesterol and cardiovascular risk",
      "Limit sodium intake",
      "Avoid regular use of NSAIDs (e.g. ibuprofen) where possible",
    ],
  },
  3: {
    monitoring: "Recheck kidney function in 3–6 months.",
    action: "Consider a nephrology consult to plan ongoing management.",
    checklist: [
      "Monitor for anemia and bone/mineral changes",
      "Review all medications for kidney safety with your doctor",
      "Tighten blood pressure and blood sugar targets",
      "Discuss dietary protein and sodium intake with a dietitian",
    ],
  },
  4: {
    monitoring: "Recheck kidney function in 3 months.",
    action: "Nephrology referral recommended if not already under specialist care.",
    checklist: [
      "Begin dialysis/transplant planning discussions",
      "Monitor closely for anemia, bone disease, and electrolyte imbalance",
      "Review all medications and dosing with your care team",
      "Get vaccinated per your doctor's guidance ahead of potential dialysis",
    ],
  },
  5: {
    monitoring: "Requires close, ongoing specialist monitoring.",
    action: "Urgent nephrology care needed — dialysis or transplant evaluation is typically required.",
    checklist: [
      "Confirm active nephrology / renal care team involvement",
      "Discuss dialysis access or transplant evaluation timelines",
      "Closely monitor fluid balance, potassium, and blood pressure",
      "Involve family/caregivers in care planning",
    ],
  },
};
