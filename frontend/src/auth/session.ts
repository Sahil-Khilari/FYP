import { useSyncExternalStore } from "react";
import { api, setUnauthorizedHandler } from "../api/client";
import type { Gender, User } from "../types";
import { resetAssessments } from "../data/assessmentStore";

// The signed-in user, shared by every page. "loading" until the server has answered
// whether this browser has a valid session.

export interface AuthState {
  status: "loading" | "signed_in" | "signed_out";
  user: User | null;
}

let state: AuthState = { status: "loading", user: null };
const listeners = new Set<() => void>();

function set(next: AuthState) {
  state = next;
  listeners.forEach((l) => l());
}

export function setUser(user: User | null) {
  if (!user) resetAssessments();
  set(user ? { status: "signed_in", user } : { status: "signed_out", user: null });
}

setUnauthorizedHandler(() => setUser(null));

export async function refreshSession() {
  try {
    setUser(await api<User>("/auth/me"));
  } catch {
    setUser(null);
  }
}

export async function signIn(email: string, password: string) {
  setUser(await api<User>("/auth/login", { body: { email, password } }));
}

export interface SignupData {
  name: string;
  email: string;
  password: string;
  date_of_birth: string | null;
  gender: Gender | null;
}

export async function signUp(data: SignupData) {
  setUser(await api<User>("/auth/signup", { body: data }));
}

export async function signOut() {
  try {
    await api("/auth/logout", { method: "POST" });
  } finally {
    setUser(null);
  }
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useAuth(): AuthState {
  return useSyncExternalStore(subscribe, () => state, () => state);
}

/** The signed-in user (only inside pages that require signing in). */
export function useUser(): User {
  const { user } = useAuth();
  if (!user) throw new Error("useUser() used outside a signed-in page");
  return user;
}
