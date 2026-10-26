import { useSyncExternalStore } from "react";
import { api } from "../api/client";
import type { Assessment, AssessmentInput, FieldProvenance, InputSource } from "../types";

// The signed-in user's assessments, loaded from the server (which runs the models and stores
// every result in its database). Pages read them synchronously: AppLayout waits for the first
// load before showing any page.

export interface AssessmentsState {
  status: "idle" | "loading" | "ready" | "error";
  list: Assessment[];
  error: string | null;
}

let state: AssessmentsState = { status: "idle", list: [], error: null };
const listeners = new Set<() => void>();

function set(next: Partial<AssessmentsState>) {
  state = { ...state, ...next };
  listeners.forEach((l) => l());
}

export async function loadAssessments() {
  if (state.status === "loading") return;
  set({ status: "loading", error: null });
  try {
    set({ status: "ready", list: await api<Assessment[]>("/assessments") });
  } catch (e) {
    set({ status: "error", error: e instanceof Error ? e.message : "Could not load your assessments." });
  }
}

export interface NewAssessment {
  input_source: InputSource;
  input_data: AssessmentInput;
  field_provenance?: Partial<Record<keyof AssessmentInput, FieldProvenance>>;
}

/** Newest report date first, then newest entry (the server's order). */
export function byReportDate(a: Assessment, b: Assessment): number {
  return b.report_date.localeCompare(a.report_date) || b.created_at.localeCompare(a.created_at);
}

/** Sends the values to the server, which runs the models and saves the result. */
export async function createAssessment(data: NewAssessment): Promise<Assessment> {
  const saved = await api<Assessment>("/assessments", { body: data });
  set({ list: [saved, ...state.list].sort(byReportDate) });
  return saved;
}

export async function deleteAssessment(id: string) {
  await api(`/assessments/${encodeURIComponent(id)}`, { method: "DELETE" });
  set({ list: state.list.filter((a) => a.assessment_id !== id) });
}

/** Forget everything (on sign-out). */
export function resetAssessments() {
  set({ status: "idle", list: [], error: null });
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useAssessmentsState(): AssessmentsState {
  return useSyncExternalStore(subscribe, () => state, () => state);
}

/** All of the user's assessments, newest report date first. */
export function useAssessments(): Assessment[] {
  return useAssessmentsState().list;
}

export function useAssessment(id: string | undefined): Assessment | undefined {
  const all = useAssessments();
  return id ? all.find((a) => a.assessment_id === id) : undefined;
}

export function useLatestAssessment(): Assessment | undefined {
  return useAssessments()[0];
}
