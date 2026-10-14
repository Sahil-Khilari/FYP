// Loads the models and results exported by `python -m src.export_frontend`.
import modelsJson from "./generated/models.json";
import metricsJson from "./generated/metrics.json";
import { createAssessor, type ExportedModels } from "./assess.ts";

export interface MetricRow {
  model: string;
  version: "default" | "tuned" | "app";
  cutoff: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  roc_auc: number;
  pr_auc: number;
  specificity?: number;
  brier?: number;
  quadratic_kappa?: number;
}

export interface TaskMetrics {
  patients: number;
  development: number;
  test: number;
  class_counts: Record<string, number>;
  features: number;
  results: MetricRow[];
}

export interface ExportedMetrics {
  cohort: { description: string; patients: number };
  tasks: Record<"A_stage" | "B_onset" | "C_progression", TaskMetrics>;
}

export const MODELS = modelsJson as unknown as ExportedModels;
export const METRICS = metricsJson as unknown as ExportedMetrics;
export const assessor = createAssessor(MODELS);
