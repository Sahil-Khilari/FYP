import type { ReportExtraction } from "../types";

// The values read from an uploaded report, kept between the upload page and the review page
// (in this tab only; the report file itself is never stored anywhere).

export interface ReportDraft {
  fileName: string;
  extraction: ReportExtraction;
}

const KEY = "renalsense:report-draft";
let memory: ReportDraft | null = null;

export function saveDraft(draft: ReportDraft) {
  memory = draft;
  try {
    window.sessionStorage.setItem(KEY, JSON.stringify(draft));
  } catch {
    // Storage unavailable: the in-memory copy is used.
  }
}

export function loadDraft(): ReportDraft | null {
  try {
    const raw = window.sessionStorage.getItem(KEY);
    if (raw) return JSON.parse(raw) as ReportDraft;
  } catch {
    // Fall back to the in-memory copy.
  }
  return memory;
}

export function clearDraft() {
  memory = null;
  try {
    window.sessionStorage.removeItem(KEY);
  } catch {
    // Nothing stored.
  }
}
