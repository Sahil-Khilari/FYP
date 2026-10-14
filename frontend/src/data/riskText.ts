import type { RiskTask } from "../types";

export const RISK_TASK_TITLE: Record<RiskTask, string> = {
  onset: "Risk of developing CKD within 1 year",
  progression: "Risk of CKD progression within 1 year",
};

export const RISK_TASK_DETAIL: Record<RiskTask, string> = {
  onset:
    "eGFR is 60 or above, so the onset model was used: the probability that this patient meets the CKD definition (eGFR below 60 for 90 days, or a CKD diagnosis) within the next year.",
  progression:
    "eGFR is below 60, so the progression model was used: the probability of a sustained eGFR fall of 40% or more, or kidney failure / dialysis, within the next year.",
};

export const RISK_EVENT: Record<RiskTask, string> = {
  onset: "CKD onset",
  progression: "CKD progression",
};
