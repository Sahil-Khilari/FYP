// Calls the RenalSense server (backend/renalsense/main.py). The session is an HTTP-only
// cookie set by the server, so the browser sends it automatically and scripts cannot read it.

export class ApiError extends Error {
  status: number;
  /** Field-level messages for form inputs, e.g. { age: "..." }. */
  fields: Record<string, string>;

  constructor(message: string, status: number, fields: Record<string, string> = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

let onUnauthorized: (() => void) | null = null;

/** Called when the server answers 401 (signed out or session ended). */
export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler;
}

export async function api<T>(path: string, options: { method?: string; body?: unknown; form?: FormData } = {}): Promise<T> {
  const { method = options.body !== undefined || options.form ? "POST" : "GET", body, form } = options;
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method,
      credentials: "same-origin",
      headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
      body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
    });
  } catch {
    throw new ApiError("Cannot reach the RenalSense server. Check that it is running and try again.", 0);
  }
  if (res.status === 204) return undefined as T;
  let data: { detail?: unknown; fields?: Record<string, string> } | null = null;
  try {
    data = await res.json();
  } catch {
    // Not JSON (for example an HTML error page from a proxy).
  }
  if (!res.ok) {
    if (res.status === 401 && !path.startsWith("/auth/")) onUnauthorized?.();
    const message = typeof data?.detail === "string" ? data.detail : `The request failed (error ${res.status}).`;
    throw new ApiError(message, res.status, data?.fields ?? {});
  }
  return data as T;
}

export function errorMessage(e: unknown): string {
  return e instanceof Error ? e.message : "Something went wrong. Please try again.";
}
