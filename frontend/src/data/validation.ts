import type { AssessmentInput } from "../types";
import { FIELD_DEFINITIONS, type FieldKey } from "./clinicalReference";

export type FieldErrors = Partial<Record<FieldKey, string>>;

const EMPTY_INPUT: AssessmentInput = {
  age: null, gender: null, weight: null, height: null, serumCreatinine: null, egfr: null, bloodUrea: null, urea: null,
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
  return errors;
}
