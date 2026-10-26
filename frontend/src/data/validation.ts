import type { AssessmentInput } from "../types";
import { FIELD_DEFINITIONS, type FieldKey } from "./clinicalReference";
import { todayIso } from "../utils/format";

export type FieldErrors = Partial<Record<FieldKey, string>>;

const EMPTY_INPUT: AssessmentInput = {
  report_date: null, age: null, gender: null, weight: null, height: null, serumCreatinine: null, egfr: null, bloodUrea: null, urea: null,
  albumin: null, sodium: null, potassium: null, hemoglobin: null, systolicBP: null, diastolicBP: null, diabetes: null,
  hypertension: null, cardiovascularDisease: null, pedalEdema: null, appetite: null, anemia: null,
};

/** A complete input record: every field present, empty ones as null. */
export function completeInput(values: Partial<AssessmentInput>): AssessmentInput {
  const out = { ...EMPTY_INPUT } as Record<FieldKey, unknown>;
  for (const key of Object.keys(EMPTY_INPUT) as FieldKey[]) {
    const v = values[key];
    out[key] = v === undefined || (typeof v === "number" && Number.isNaN(v)) ? null : v;
  }
  return out as unknown as AssessmentInput;
}

/** Field-level errors; an empty object means the input can be assessed. */
export function validateAssessmentInput(values: Partial<AssessmentInput>): FieldErrors {
  const errors: FieldErrors = {};
  for (const def of FIELD_DEFINITIONS) {
    const v = values[def.key];
    const empty = v === null || v === undefined || (typeof v === "number" && Number.isNaN(v));
    if (empty) {
      if (def.required) errors[def.key] = `${def.label} is required.`;
      continue;
    }
    if (def.type === "number" && typeof v === "number") {
      if (def.min !== undefined && v < def.min) errors[def.key] = `Must be at least ${def.min}${def.unit ? ` ${def.unit}` : ""}.`;
      if (def.max !== undefined && v > def.max) errors[def.key] = `Must be at most ${def.max}${def.unit ? ` ${def.unit}` : ""}.`;
    }
  }
  if (!errors.report_date && values.report_date && values.report_date > todayIso()) {
    errors.report_date = "The report date cannot be in the future.";
  }
  if (!errors.age && typeof values.age === "number" && values.age < 18) {
    errors.age = "The models were developed for adults (18 years or older).";
  }
  if (!errors.serumCreatinine && typeof values.serumCreatinine === "number" && values.serumCreatinine <= 0) {
    errors.serumCreatinine = "Must be greater than 0.";
  }
  const egfrEmpty = values.egfr === null || values.egfr === undefined;
  if (egfrEmpty && values.gender && values.gender !== "male" && values.gender !== "female") {
    errors.egfr = "Enter eGFR: it can only be calculated from creatinine for male or female sex.";
  }
  Object.assign(errors, consistencyErrors(values, errors));
  return errors;
}

/** CKD-EPI 2021 race-free eGFR, as on the server (backend/renalsense/model.py). */
export function egfrCkdEpi2021(creatinine: number, age: number, female: boolean): number {
  const kappa = female ? 0.7 : 0.9;
  const alpha = female ? -0.241 : -0.302;
  const ratio = creatinine / kappa;
  return 142 * Math.min(ratio, 1) ** alpha * Math.max(ratio, 1) ** -1.2 * 0.9938 ** age * (female ? 1.012 : 1);
}

/** eGFR calculated from the current creatinine, age and sex, rounded; null when those are missing or invalid. */
export function calculatedEgfr(v: Partial<AssessmentInput>): number | null {
  const num = (x: unknown): x is number => typeof x === "number" && !Number.isNaN(x);
  if (!num(v.serumCreatinine) || v.serumCreatinine <= 0 || !num(v.age) || v.age <= 0) return null;
  if (v.gender !== "male" && v.gender !== "female") return null;
  return Math.round(egfrCkdEpi2021(v.serumCreatinine, v.age, v.gender === "female"));
}

/** Values that cannot all be right together (the same rules as the server's). */
function consistencyErrors(v: Partial<AssessmentInput>, found: FieldErrors): FieldErrors {
  const out: FieldErrors = {};
  const num = (x: unknown): x is number => typeof x === "number" && !Number.isNaN(x);
  if (!found.diastolicBP && num(v.systolicBP) && num(v.diastolicBP) && v.diastolicBP >= v.systolicBP) {
    out.diastolicBP = "Must be lower than the systolic (top) number.";
  }
  if (!found.urea && num(v.bloodUrea) && num(v.urea) && v.bloodUrea > 0 && Math.abs(v.urea / 2.14 - v.bloodUrea) / v.bloodUrea > 0.3) {
    out.urea = `Does not match blood urea nitrogen ${v.bloodUrea} (urea is about 2.14 × BUN). Enter only the one on your report.`;
  }
  if (!found.egfr && num(v.egfr) && num(v.serumCreatinine) && v.serumCreatinine > 0 && num(v.age) && (v.gender === "male" || v.gender === "female")) {
    const calc = egfrCkdEpi2021(v.serumCreatinine, v.age, v.gender === "female");
    if (Math.abs(v.egfr - calc) / calc > 0.35) {
      out.egfr = `Does not match creatinine ${v.serumCreatinine} (which gives about ${Math.round(calc)}). Check both, or leave eGFR empty to calculate it.`;
    }
  }
  return out;
}
