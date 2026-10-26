// ===== Shapes of the data exchanged with the RenalSense server =====
// (backend/renalsense/main.py and model.py produce exactly these.)

/** The signed-in account. */
export interface User {
  id: number;
  name: string;
  email: string;
  date_of_birth: string | null;
  gender: Gender | null;
  created_at: string;
}

export type Gender = "male" | "female" | "other" | "prefer_not_to_say";

export type InputSource = "manual" | "ocr";

export type RiskLevel = "low" | "moderate" | "high" | "very_high";

export type CKDStage = 1 | 2 | 3 | 4 | 5;

// ----- Assessment input (the clinical values captured for a single assessment) -----

export interface AssessmentInput {
  /** Date of the blood test ("YYYY-MM-DD"): reports are ordered by it and earlier ones become history. */
  report_date: string | null;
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
  /** Line of the report the value was read from. */
  source_text?: string;
  /** For example "converted from µmol/L". */
  note?: string;
}

/** The conditions the models use; read from a report's clinical history when it mentions them. */
export type ConditionKey = "hypertension" | "diabetes" | "cardiovascularDisease";

/** What the server read from an uploaded report (POST /api/reports/extract). */
export interface ReportExtraction {
  method: "pdf-text" | "pdf-ocr" | "ocr";
  fields: OCRExtractedField[];
  patient: Partial<Pick<AssessmentInput, "age" | "gender" | "weight" | "height" | ConditionKey>>;
  warnings: string[];
  lines_read: number;
}

// ----- Prediction -----

/** Where a result lies against the usual adult range. */
export type ValueStatus = "low" | "borderline" | "normal" | "high";

export interface FeatureImportance {
  feature: string;
  value: number | string;
  unit?: string;
  importance: number; // 0-1 share of the total absolute SHAP contribution
  direction?: "increases_risk" | "decreases_risk" | "neutral";
  explanation?: string;
  /** Key into the plain-language descriptions (src/data/plainLanguage.ts). */
  key?: string;
  /** SHAP value: change in the 1-year probability (0-1) compared with a typical patient. */
  contribution?: number;
  /** The typical patient's value this one is compared with. */
  typical_value?: number | string;
}

export type RiskTask = "onset" | "progression";

/** History inputs of the follow-up models, computed by the server from the user's earlier reports. */
export interface FollowupHistory {
  n_followups: number;
  years_followed: number;
  egfr_prev: number;
  days_since_prev: number;
  egfr_change_prev: number;
  egfr_rate_prev: number | null;
  egfr_usual_12m: number | null;
  egfr_change_usual_pct: number | null;
  egfr_best_12m: number | null;
  days_since_best_12m: number | null;
  egfr_trend_per_year: number | null;
  previous_report_date: string;
  ckd_confirmed: boolean;
  /** Values missing from this report, taken from an earlier one (within a year). */
  carried_forward: { field: string; value: number; report_date: string }[];
}

/** 1-year risk: the follow-up model when an earlier report is 30-365 days before this one, else the
 * snapshot model (onset when eGFR >= 60, progression when eGFR < 60). */
export interface RiskEstimate {
  task: RiskTask;
  /** What the probability is the chance of, e.g. "1-year chance of developing CKD". */
  outcome?: string;
  probability: number; // 0-1, calibrated
  cutoff: number; // the model's F1-optimal decision cutoff, on the same calibrated scale
  horizon_years: number;
  model_test_roc_auc: number;
  /** Probability for a typical patient (the SHAP reference); probability = this + sum of contributions. */
  typical_probability?: number;
  /** Set when eGFR is below 15: the progression model does not apply in the kidney failure range. */
  note?: string;
  model?: "followup" | "snapshot";
  history?: FollowupHistory;
  /** Why the follow-up model was not used. */
  fallback_reason?: string;
}

/** Clinical assessment score and the 50:50 hybrid score (follow-up model only). */
export interface HybridResult {
  final_score: number | null;
  band: string | null;
  threshold: number;
  band_note: string;
  clinical_score: number | null;
  criteria_met: number;
  criteria_assessable: number;
  criteria: { key: string; description: string; status: "met" | "not met" | "not assessable"; rationale: string; reference: string }[];
  ml_model: string;
  ml_probability_pct: number;
  outcome: string;
  window: string;
  clinical_alert: boolean;
  alert_reasons: string[];
  not_on_form: string;
  unavailable: string | null;
  disclaimer: string;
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
  hybrid?: HybridResult | null;
  stage_model?: StageModelEstimate;
  /** Model inputs that were left empty; the estimate is less reliable when this list is long. */
  missing_inputs?: string[];
  /** Identifies the models that produced this result; saved results from older models are recomputed. */
  model_version?: string;
}

// ----- Assessment (full record) -----

export interface Assessment {
  assessment_id: string;
  input_source: InputSource;
  input_data: AssessmentInput;
  field_provenance?: Partial<Record<keyof AssessmentInput, FieldProvenance>> | null;
  prediction: PredictionResult;
  /** Blood-test date ("YYYY-MM-DD"); the entry date for assessments saved before report dates existed. */
  report_date: string;
  created_at: string;
  /** Built-in example patient (its prediction is still computed by the model). */
  is_example?: boolean;
}
