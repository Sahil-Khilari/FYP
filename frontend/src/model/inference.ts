// Runs the exported ReLU networks in the browser. Mirrors, step by step, what
// scikit-learn and PyTorch do in the Python pipeline (src/preprocess.py, src/models.py):
//   1. SimpleImputer(strategy="median", add_indicator=True)
//   2. StandardScaler
//   3. Linear -> ReLU -> ... -> Linear, then sigmoid (two classes) or softmax (three classes)
// This file has no imports so it can also be run by scripts/verify-model.ts in Node.

export interface ExportedLayer {
  in: number;
  out: number;
  weight: number[]; // row-major, out x in
  bias: number[];
}

export interface ExportedPreprocess {
  columns: string[];
  kept: number[]; // columns kept by the imputer (all-empty training columns are dropped)
  medians: number[];
  indicator: number[]; // columns that get an extra "was missing" flag
  mean: number[];
  scale: number[];
}

export interface ExportedModel {
  classes: string[];
  cutoff: number | null;
  preprocess: ExportedPreprocess;
  layers: ExportedLayer[];
  test_roc_auc: number;
}

/** Feature row in model column order; null means "not measured". */
export type FeatureRow = (number | null)[];

export function preprocess(model: ExportedModel, row: FeatureRow): number[] {
  const p = model.preprocess;
  if (row.length !== p.columns.length) {
    throw new Error(`Expected ${p.columns.length} features, got ${row.length}`);
  }
  const isMissing = (v: number | null) => v === null || Number.isNaN(v);
  const imputed = p.kept.map((i) => (isMissing(row[i]) ? p.medians[i] : (row[i] as number)));
  const flags = p.indicator.map((i) => (isMissing(row[i]) ? 1 : 0));
  const x = [...imputed, ...flags];
  if (x.length !== p.mean.length) {
    throw new Error(`Preprocessing produced ${x.length} values, scaler expects ${p.mean.length}`);
  }
  return x.map((v, j) => (v - p.mean[j]) / p.scale[j]);
}

export function forward(model: ExportedModel, x: number[]): number[] {
  let h = x;
  model.layers.forEach((layer, li) => {
    if (h.length !== layer.in) throw new Error(`Layer ${li} expects ${layer.in} inputs, got ${h.length}`);
    const out = new Array<number>(layer.out);
    for (let o = 0; o < layer.out; o++) {
      let s = layer.bias[o];
      const base = o * layer.in;
      for (let i = 0; i < layer.in; i++) s += layer.weight[base + i] * h[i];
      out[o] = li < model.layers.length - 1 ? Math.max(0, s) : s; // ReLU on hidden layers only
    }
    h = out;
  });
  return h;
}

/** Class probabilities, in the order of model.classes. */
export function predictProba(model: ExportedModel, row: FeatureRow): number[] {
  const logits = forward(model, preprocess(model, row));
  if (logits.length === 1) {
    const p = 1 / (1 + Math.exp(-logits[0]));
    return [1 - p, p];
  }
  const m = Math.max(...logits);
  const e = logits.map((z) => Math.exp(z - m));
  const sum = e.reduce((a, b) => a + b, 0);
  return e.map((v) => v / sum);
}
