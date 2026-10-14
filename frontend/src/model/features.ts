// Turns the values entered in one assessment into the feature row the models expect.
// The models were trained on patients' hospital records summarised per test
// (first, last, minimum, maximum, mean, count and yearly trend; see src/features.py).
// A single assessment is one set of results, so each entered test gives
// first = last = minimum = maximum = mean = the value, count = 1, and no trend.
// Tests that were not entered are "not measured": their statistics are empty and
// their count is 0, exactly as for an untested patient in the training data.

import type { AssessmentInput } from "../types";
import type { FeatureRow } from "./inference.ts";

/** CKD-EPI 2021 race-free eGFR (mL/min/1.73 m²), same formula as src/labels.py. */
export function egfrCkdEpi2021(creatinine: number, age: number, female: boolean): number {
  const kappa = female ? 0.7 : 0.9;
  const alpha = female ? -0.241 : -0.302;
  const ratio = creatinine / kappa;
  const egfr = 142 * Math.min(ratio, 1) ** alpha * Math.max(ratio, 1) ** -1.2 * 0.9938 ** age;
  return egfr * (female ? 1.012 : 1);
}

/** Blood urea nitrogen in mg/dL: the "Blood Urea" field, or "Urea" converted (urea = BUN × 2.14). */
export function bunFromInput(input: AssessmentInput): number | null {
  if (input.bloodUrea !== null && input.bloodUrea !== undefined) return input.bloodUrea;
  if (input.urea !== null && input.urea !== undefined) return input.urea / 2.14;
  return null;
}

const LAB_STATS = ["first", "last", "min", "max", "mean"] as const;

/** Named feature values for one assessment; everything not set here is filled by featureRow(). */
export function featureValues(input: AssessmentInput, egfr: number | null): Record<string, number | null> {
  const v: Record<string, number | null> = {};
  v.age = input.age;
  v.female = input.gender === "female" ? 1 : input.gender === "male" ? 0 : null;

  const bun = bunFromInput(input);
  const labs: Record<string, number | null> = {
    creatinine: input.serumCreatinine,
    egfr,
    bun,
    albumin: input.albumin,
    sodium: input.sodium,
    potassium: input.potassium,
    hemoglobin: input.hemoglobin,
  };
  for (const [lab, value] of Object.entries(labs)) {
    if (value === null || value === undefined) continue;
    for (const stat of LAB_STATS) v[`${lab}_${stat}`] = value;
    v[`${lab}_count`] = 1;
    v[`${lab}_slope`] = null; // a trend needs at least two tests
  }
  if (bun !== null && input.serumCreatinine) v.bun_creatinine_ratio = bun / input.serumCreatinine;

  v.sbp_mean = input.systolicBP;
  v.dbp_mean = input.diastolicBP;
  v.weight_kg_last = input.weight;
  v.height_cm_last = input.height;
  v.bmi_last = input.weight && input.height ? input.weight / (input.height / 100) ** 2 : null;

  v.dx_hypertension = input.hypertension ? 1 : 0;
  v.dx_diabetes = input.diabetes ? 1 : 0;
  v.dx_cardiovascular = input.cardiovascularDisease ? 1 : 0;

  v.n_admissions = 1;
  v.hospital_days = null;
  v.any_icu = 0;
  return v;
}

/** Feature row in the model's column order. Throws if a column is not understood. */
export function featureRow(columns: string[], values: Record<string, number | null>): FeatureRow {
  return columns.map((col) => {
    if (col in values) {
      const value = values[col];
      return value === undefined || value === null || Number.isNaN(value) ? null : value;
    }
    if (col.endsWith("_count")) return 0; // test never performed
    if (col.startsWith("dx_") || col.startsWith("rx_") || col === "any_icu") return 0; // not recorded
    if (/_(first|last|min|max|mean|slope)$/.test(col) || col.startsWith("urine_protein_") || col.endsWith("_last") || col.endsWith("_mean") || col.endsWith("_ratio") || col === "hospital_days") {
      return null; // not measured
    }
    throw new Error(`Unknown model feature: ${col}`);
  });
}
