// Held-out test results of the research and app models, written by `python -m src.export_frontend`.
// (The models themselves run on the RenalSense server: backend/renalsense/model.py.)
import metricsJson from "./generated/metrics.json";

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
  /** App models: the cutoff after calibration (the scale the website shows risks on). */
  cutoff_calibrated?: number;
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

export const METRICS = metricsJson as unknown as ExportedMetrics;
