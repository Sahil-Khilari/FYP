// ===== Display-shape types =====
// These describe the shape of the content each screen renders. This is a
// static UI pass — there is no auth/session/API layer behind these types,
// just enough structure to keep sample data and props consistent.

export interface Patient {
  name: string;
  email: string;
  date_of_birth: string;
  gender: Gender;
  created_at: string;
}

export type Gender = "male" | "female" | "other" | "prefer_not_to_say";

export type InputSource = "manual" | "ocr";

export type RiskLevel = "low" | "moderate" | "high" | "very_high";

export type CKDStage = 1 | 2 | 3 | 4 | 5;

// ----- Assessment input (the clinical values captured for a single assessment) -----

export interface AssessmentInput {
  age: number | null;
  gender: Gender | null;
  weight: number | null;
  height: number | null;

  serumCreatinine: number | null;
  egfr: number | null;
  bloodUrea: number | null;
  urea: number | null;
  albumin: number | null;
  sodium: number | null;
  potassium: number | null;
  hemoglobin: number | null;

  systolicBP: number | null;
  diastolicBP: number | null;
  diabetes: boolean | null;
  hypertension: boolean | null;
  cardiovascularDisease: boolean | null;
  pedalEdema: boolean | null;
  appetite: "good" | "poor" | null;
  anemia: boolean | null;
}

export type FieldProvenance = "manual" | "ocr" | "ocr_edited";

// ----- OCR -----

export interface OCRExtractedField {
  key: keyof AssessmentInput;
  label: string;
  value: number | string | boolean | null;
  unit: string;
  referenceRange?: string;
  confidence: number; // 0-1
  provenance: FieldProvenance;
}

// ----- Prediction -----

export interface FeatureImportance {
  feature: string;
  value: number | string;
  unit?: string;
  importance: number; // 0-1 relative contribution
  direction?: "increases_risk" | "decreases_risk" | "neutral";
  explanation?: string;
}

export type RiskTask = "onset" | "progression";

/** 1-year risk from the onset model (eGFR >= 60) or the progression model (eGFR < 60). */
export interface RiskEstimate {
  task: RiskTask;
  probability: number; // 0-1
  cutoff: number; // the model's F1-optimal decision cutoff
  horizon_years: number;
  model_test_roc_auc: number;
}

/** Severity estimated by the stage model, which does not see creatinine or eGFR. */
export interface StageModelEstimate {
  classes: string[];
  probabilities: number[];
  predicted: number; // index into classes
}

export interface OutcomeEstimate {
  survival_probability: number; // 0-1
  time_horizon: string;
  model_confidence?: number;
  contributing_factors?: string[];
}

export interface PredictionResult {
  assessment_id: string;
  stage: CKDStage;
  confidence?: number; // 0-1, optional per spec
  egfr?: number;
  creatinine?: number;
  risk_level?: RiskLevel;
  feature_importance?: FeatureImportance[];
  outcome?: OutcomeEstimate;
  egfr_source?: "entered" | "calculated";
  risk?: RiskEstimate;
  stage_model?: StageModelEstimate;
  /** Model inputs that were left empty; the estimate is less reliable when this list is long. */
  missing_inputs?: string[];
}

// ----- Assessment (full record) -----

export interface Assessment {
  assessment_id: string;
  input_source: InputSource;
  input_data: AssessmentInput;
  field_provenance?: Partial<Record<keyof AssessmentInput, FieldProvenance>>;
  prediction: PredictionResult;
  created_at: string;
  /** Built-in example patient (its prediction is still computed by the model). */
  is_example?: boolean;
}
