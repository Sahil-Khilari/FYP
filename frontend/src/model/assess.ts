// Runs one assessment through the exported models.
//   - eGFR: entered by the user, or calculated from creatinine (CKD-EPI 2021).
//   - CKD stage: KDIGO GFR category of that eGFR (stage 1-5).
//   - Stage model: the ReLU network trained without creatinine and eGFR, giving an
//     independent estimate of severity from the other values; reported as agreement.
//   - 1-year risk: the tuned ReLU onset model when eGFR >= 60 (no CKD by eGFR), or the
//     tuned ReLU progression model when eGFR < 60.
//   - Factors: each entered value is removed (or a yes/no answer flipped) and the risk
//     recomputed; the change is that value's contribution for this assessment.

import type { AssessmentInput, CKDStage, FeatureImportance, PredictionResult, RiskLevel, RiskTask } from "../types";
import { predictProba, type ExportedModel } from "./inference.ts";
import { bunFromInput, egfrCkdEpi2021, featureRow, featureValues } from "./features.ts";

export interface ExportedModels {
  A_stage: ExportedModel;
  B_onset: ExportedModel;
  C_progression: ExportedModel;
}

export type PredictionCore = Omit<PredictionResult, "assessment_id">;

export function stageFromEgfr(egfr: number): CKDStage {
  if (egfr >= 90) return 1;
  if (egfr >= 60) return 2;
  if (egfr >= 30) return 3;
  if (egfr >= 15) return 4;
  return 5;
}

/** Index of the stage model's class (mild G1-G2, moderate G3, severe G4-G5) that matches a stage. */
export function stageClassIndex(stage: CKDStage): number {
  return stage <= 2 ? 0 : stage === 3 ? 1 : 2;
}

/** Risk level relative to the model's F1-optimal cutoff. */
export function riskLevel(probability: number, cutoff: number): RiskLevel {
  if (probability < cutoff / 2) return "low";
  if (probability < cutoff) return "moderate";
  if (probability < (1 + cutoff) / 2) return "high";
  return "very_high";
}

const round1 = (v: number) => Math.round(v * 10) / 10;
const TASK_LABEL: Record<RiskTask, string> = { onset: "CKD onset", progression: "CKD progression" };

interface FactorSpec {
  feature: string;
  present: (i: AssessmentInput) => boolean;
  value: (i: AssessmentInput, egfr: number) => number | string;
  unit?: string;
  kind: "remove" | "flip";
  /** Counterfactual input (and whether eGFR is removed too). */
  change: (i: AssessmentInput) => { input: AssessmentInput; dropEgfr?: boolean };
}

const has = (v: unknown) => v !== null && v !== undefined;

/** Optional values the models use; listed when left empty. */
const OPTIONAL_INPUTS: [string, (i: AssessmentInput) => boolean][] = [
  ["Blood urea", (i) => bunFromInput(i) !== null],
  ["Albumin", (i) => has(i.albumin)],
  ["Sodium", (i) => has(i.sodium)],
  ["Potassium", (i) => has(i.potassium)],
  ["Hemoglobin", (i) => has(i.hemoglobin)],
  ["Systolic blood pressure", (i) => has(i.systolicBP)],
  ["Diastolic blood pressure", (i) => has(i.diastolicBP)],
  ["Weight", (i) => has(i.weight)],
  ["Height", (i) => has(i.height)],
  ["Diabetes", (i) => has(i.diabetes)],
  ["Hypertension", (i) => has(i.hypertension)],
  ["Cardiovascular disease", (i) => has(i.cardiovascularDisease)],
];
const yesNo = (v: boolean | null) => (v ? "Yes" : "No");

const FACTORS: FactorSpec[] = [
  { feature: "eGFR", unit: "mL/min/1.73m²", kind: "remove", present: () => true, value: (_i, e) => round1(e),
    change: (i) => ({ input: { ...i, serumCreatinine: null, egfr: null }, dropEgfr: true }) },
  { feature: "Blood Urea Nitrogen", unit: "mg/dL", kind: "remove", present: (i) => bunFromInput(i) !== null,
    value: (i) => round1(bunFromInput(i) ?? 0), change: (i) => ({ input: { ...i, bloodUrea: null, urea: null } }) },
  { feature: "Albumin", unit: "g/dL", kind: "remove", present: (i) => has(i.albumin), value: (i) => i.albumin ?? 0,
    change: (i) => ({ input: { ...i, albumin: null } }) },
  { feature: "Sodium", unit: "mEq/L", kind: "remove", present: (i) => has(i.sodium), value: (i) => i.sodium ?? 0,
    change: (i) => ({ input: { ...i, sodium: null } }) },
  { feature: "Potassium", unit: "mEq/L", kind: "remove", present: (i) => has(i.potassium), value: (i) => i.potassium ?? 0,
    change: (i) => ({ input: { ...i, potassium: null } }) },
  { feature: "Hemoglobin", unit: "g/dL", kind: "remove", present: (i) => has(i.hemoglobin), value: (i) => i.hemoglobin ?? 0,
    change: (i) => ({ input: { ...i, hemoglobin: null } }) },
  { feature: "Blood Pressure", unit: "mmHg", kind: "remove", present: (i) => has(i.systolicBP),
    value: (i) => (has(i.diastolicBP) ? `${i.systolicBP}/${i.diastolicBP}` : `${i.systolicBP}`),
    change: (i) => ({ input: { ...i, systolicBP: null, diastolicBP: null } }) },
  { feature: "BMI", unit: "kg/m²", kind: "remove", present: (i) => has(i.weight) && has(i.height),
    value: (i) => round1((i.weight as number) / ((i.height as number) / 100) ** 2),
    change: (i) => ({ input: { ...i, weight: null, height: null } }) },
  { feature: "Age", unit: "years", kind: "remove", present: (i) => has(i.age), value: (i) => i.age ?? 0,
    change: (i) => ({ input: { ...i, age: null } }) },
  { feature: "Diabetes", kind: "flip", present: (i) => has(i.diabetes), value: (i) => yesNo(i.diabetes),
    change: (i) => ({ input: { ...i, diabetes: !i.diabetes } }) },
  { feature: "Hypertension", kind: "flip", present: (i) => has(i.hypertension), value: (i) => yesNo(i.hypertension),
    change: (i) => ({ input: { ...i, hypertension: !i.hypertension } }) },
  { feature: "Cardiovascular Disease", kind: "flip", present: (i) => has(i.cardiovascularDisease),
    value: (i) => yesNo(i.cardiovascularDisease),
    change: (i) => ({ input: { ...i, cardiovascularDisease: !i.cardiovascularDisease } }) },
];

export function createAssessor(models: ExportedModels) {
  const probability = (model: ExportedModel, input: AssessmentInput, egfr: number | null) =>
    predictProba(model, featureRow(model.preprocess.columns, featureValues(input, egfr)));

  function explain(model: ExportedModel, task: RiskTask, input: AssessmentInput, egfr: number, p: number): FeatureImportance[] {
    const rows = FACTORS.filter((f) => f.present(input)).map((f) => {
      const { input: changed, dropEgfr } = f.change(input);
      const delta = p - probability(model, changed, dropEgfr ? null : egfr)[1];
      return { f, delta };
    });
    const total = rows.reduce((s, r) => s + Math.abs(r.delta), 0);
    return rows.map(({ f, delta }) => {
      const pp = Math.abs(delta * 100).toFixed(1);
      const direction: FeatureImportance["direction"] = delta > 0.005 ? "increases_risk" : delta < -0.005 ? "decreases_risk" : "neutral";
      const versus = f.kind === "flip" ? `answering "${f.value(input, egfr) === "Yes" ? "No" : "Yes"}"` : "leaving this value out";
      const explanation =
        direction === "neutral"
          ? `Has little effect on the estimated 1-year ${TASK_LABEL[task]} risk for this assessment.`
          : `Compared with ${versus}, this ${direction === "increases_risk" ? "raises" : "lowers"} the estimated 1-year ${TASK_LABEL[task]} risk by ${pp} percentage points.`;
      return {
        feature: f.feature,
        value: f.value(input, egfr),
        unit: f.unit,
        importance: total > 0 ? Math.abs(delta) / total : 0,
        direction,
        explanation,
      };
    });
  }

  function assess(input: AssessmentInput): PredictionCore {
    if (input.age === null || input.serumCreatinine === null) {
      throw new Error("Age and serum creatinine are required.");
    }
    const female = input.gender === "female";
    const entered = has(input.egfr);
    if (!entered && input.gender !== "female" && input.gender !== "male") {
      throw new Error("eGFR must be entered when sex is not male or female.");
    }
    const egfr = round1(entered ? (input.egfr as number) : egfrCkdEpi2021(input.serumCreatinine, input.age, female));
    const stage = stageFromEgfr(egfr);

    const stageModel = models.A_stage;
    const stageProbs = probability(stageModel, input, egfr);
    const predicted = stageProbs.indexOf(Math.max(...stageProbs));

    const task: RiskTask = egfr >= 60 ? "onset" : "progression";
    const model = task === "onset" ? models.B_onset : models.C_progression;
    const cutoff = model.cutoff ?? 0.5;
    const p = probability(model, input, egfr)[1];
    const factors = explain(model, task, input, egfr, p);

    return {
      stage,
      confidence: stageProbs[stageClassIndex(stage)],
      egfr,
      creatinine: input.serumCreatinine,
      egfr_source: entered ? "entered" : "calculated",
      missing_inputs: OPTIONAL_INPUTS.filter(([, present]) => !present(input)).map(([label]) => label),
      risk_level: riskLevel(p, cutoff),
      feature_importance: factors,
      stage_model: { classes: stageModel.classes, probabilities: stageProbs, predicted },
      risk: { task, probability: p, cutoff, horizon_years: 1, model_test_roc_auc: model.test_roc_auc },
      outcome: {
        survival_probability: 1 - p,
        time_horizon: "1-year horizon",
        model_confidence: model.test_roc_auc,
        contributing_factors: factors
          .filter((f) => f.direction === "increases_risk")
          .sort((a, b) => b.importance - a.importance)
          .slice(0, 4)
          .map((f) => f.feature),
      },
    };
  }

  return { assess };
}
