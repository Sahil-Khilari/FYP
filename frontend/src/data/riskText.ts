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

/** Why each follow-up model was used (routing of src/followup.py:190 and :198). */
export const RISK_FOLLOWUP_DETAIL: Record<RiskTask, string> = {
  onset:
    "eGFR is 60 or above and CKD is not confirmed, so the follow-up onset model was used: the probability that this patient meets the CKD definition (eGFR below 60 for 90 days, or a CKD diagnosis) within the next year, from this report and the eGFR history of the earlier ones.",
  progression:
    "CKD is confirmed (eGFR below 60 on two reports at least 90 days apart), so the follow-up progression model was used: the probability of an eGFR fall of 40% or more below its usual level, or kidney failure / dialysis, within the next year, from this report and the eGFR history of the earlier ones.",
};

export const RISK_EVENT: Record<RiskTask, string> = {
  onset: "CKD onset",
  progression: "CKD progression",
};
