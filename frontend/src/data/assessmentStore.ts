import { useSyncExternalStore } from "react";
import type { Assessment } from "../types";
import { EXAMPLE_ASSESSMENTS } from "./sampleContent";

// Assessments created in this browser are kept in localStorage. If storage is
// unavailable (private window, blocked site data) they are kept in memory for
// the session instead. The built-in examples are always listed after them.

const STORAGE_KEY = "ckd-assessment:assessments:v1";
const listeners = new Set<() => void>();

function isAssessment(x: unknown): x is Assessment {
  const a = x as Assessment;
  return !!a && typeof a.assessment_id === "string" && typeof a.created_at === "string" && !!a.prediction && typeof a.prediction.stage === "number";
}

function load(): Assessment[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter(isAssessment) : [];
  } catch {
    return [];
  }
}

function persist(list: Assessment[]) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
  } catch {
    // Storage unavailable: the assessment stays available for this session only.
  }
}

const byNewest = (a: Assessment, b: Assessment) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime();

let userAssessments = load();
let snapshot: Assessment[] = [...userAssessments, ...EXAMPLE_ASSESSMENTS].sort(byNewest);

function publish() {
  snapshot = [...userAssessments, ...EXAMPLE_ASSESSMENTS].sort(byNewest);
  listeners.forEach((l) => l());
}

export function addAssessment(assessment: Assessment) {
  userAssessments = [assessment, ...userAssessments];
  persist(userAssessments);
  publish();
}

export function clearSavedAssessments() {
  userAssessments = [];
  persist(userAssessments);
  publish();
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** All assessments, newest first (saved ones and the built-in examples). */
export function useAssessments(): Assessment[] {
  return useSyncExternalStore(subscribe, () => snapshot, () => snapshot);
}

export function useAssessment(id: string | undefined): Assessment | undefined {
  const all = useAssessments();
  return id ? all.find((a) => a.assessment_id === id) : undefined;
}

export function useLatestAssessment(): Assessment {
  return useAssessments()[0];
}
