// Checks that the browser implementation of the models matches Python exactly.
// Run with: npm run verify:model
import { readFileSync } from "node:fs";
import { predictProba, type ExportedModel } from "../src/model/inference.ts";
import { egfrCkdEpi2021, featureRow, featureValues } from "../src/model/features.ts";
import { createAssessor, type ExportedModels } from "../src/model/assess.ts";

const dir = new URL("../src/model/generated/", import.meta.url);
const models = JSON.parse(readFileSync(new URL("models.json", dir), "utf8")) as ExportedModels;
const fixtures = JSON.parse(readFileSync(new URL("fixtures.json", dir), "utf8")) as Record<string, { features: (number | null)[]; proba: number[] }[]>;

let failures = 0;
const check = (ok: boolean, message: string) => {
  if (!ok) { failures++; console.error("FAIL", message); }
};

// 1. Model outputs match Python on held-out test patients.
let worst = 0;
for (const [task, cases] of Object.entries(fixtures)) {
  const model = (models as unknown as Record<string, ExportedModel>)[task];
  for (const c of cases) {
    const p = predictProba(model, c.features);
    p.forEach((v, k) => { worst = Math.max(worst, Math.abs(v - c.proba[k])); });
  }
  console.log(`${task}: ${cases.length} test patients compared`);
}
check(worst < 1e-5, `largest probability difference ${worst}`);
console.log(`largest difference from Python: ${worst.toExponential(2)}`);

// 2. eGFR matches src/labels.py.
const reference: [number, number, boolean, number][] = [
  [0.6, 30, true, 123.75786412164246], [1.0, 45, false, 94.58755818693466], [1.8, 47, true, 34.53918948989387],
  [3.5, 70, false, 18.006411513051432], [0.9, 91, true, 60.35368652713293],
];
for (const [c, a, f, want] of reference) check(Math.abs(egfrCkdEpi2021(c, a, f) - want) < 1e-9, `eGFR ${c} ${a} ${f}`);
console.log("eGFR: 5 reference values checked");

// 3. Every feature name the form produces is a real model column, and a full assessment runs.
const input = {
  age: 52, gender: "female" as const, weight: 70, height: 165, serumCreatinine: 1.9, egfr: null, bloodUrea: 30, urea: null,
  albumin: 3.8, sodium: 138, potassium: 4.9, hemoglobin: 11.1, systolicBP: 142, diastolicBP: 90, diabetes: true,
  hypertension: true, cardiovascularDisease: false, pedalEdema: false, appetite: "good" as const, anemia: false,
};
// Every column a model needs must be produced by the form (none silently left to defaults).
const values = featureValues(input, 30);
for (const task of ["A_stage", "B_onset", "C_progression"] as const) {
  for (const col of models[task].preprocess.columns) check(col in values, `${task} column ${col} is not produced by the form`);
  featureRow(models[task].preprocess.columns, values);
  console.log(`${task}: all ${models[task].preprocess.columns.length} model columns come from the form`);
}
const stageCols = new Set(models.A_stage.preprocess.columns);
check(!["creatinine_mean", "egfr_mean"].some((c) => stageCols.has(c)), "stage model must not use creatinine or eGFR");

const { assess } = createAssessor(models);
for (const [label, extra] of [["CKD (progression model)", {}], ["no CKD (onset model)", { serumCreatinine: 0.8 }], ["entered eGFR", { egfr: 75 }], ["minimal input", { weight: null, height: null, bloodUrea: null, albumin: null, sodium: null, potassium: null, hemoglobin: null, diastolicBP: null, diabetes: null, hypertension: null, cardiovascularDisease: null }]] as const) {
  const r = assess({ ...input, ...extra });
  const ok = r.risk !== undefined && r.risk.probability >= 0 && r.risk.probability <= 1 && r.egfr !== undefined && [1, 2, 3, 4, 5].includes(r.stage)
    && (r.feature_importance ?? []).every((f) => Number.isFinite(f.importance)) && Math.abs((r.stage_model?.probabilities ?? []).reduce((a, b) => a + b, 0) - 1) < 1e-9;
  check(ok, `assessment "${label}" produced invalid output`);
  console.log(`assessment ${label}: eGFR ${r.egfr} (${r.egfr_source}), stage ${r.stage}, ${r.risk?.task} risk ${(r.risk!.probability * 100).toFixed(1)}% -> ${r.risk_level}, top factor ${[...(r.feature_importance ?? [])].sort((a, b) => b.importance - a.importance)[0]?.feature}`);
}

if (failures) { console.error(`${failures} check(s) failed`); process.exit(1); }
console.log("All model checks passed.");
