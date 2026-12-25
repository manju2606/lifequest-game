// Two token kinds, kept apart on purpose. A parent token never goes into the play screen,
// and a child token is held only for the browser tab (sessionStorage), not across restarts.

// Web: same-origin /api via nginx or the Vite proxy. Android: set VITE_API_BASE to the API origin.
const BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "/api/v1";
const PARENT_KEY = "lq.parent";
const CHILD_KEY = "lq.child";

export class ApiError extends Error {
  status: number;
  code: string;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function getParentToken(): string | null {
  return localStorage.getItem(PARENT_KEY);
}
export function setParentToken(token: string | null): void {
  if (token) localStorage.setItem(PARENT_KEY, token);
  else localStorage.removeItem(PARENT_KEY);
}
export function getChildToken(): string | null {
  return sessionStorage.getItem(CHILD_KEY);
}
export function setChildToken(token: string | null): void {
  if (token) sessionStorage.setItem(CHILD_KEY, token);
  else sessionStorage.removeItem(CHILD_KEY);
}

interface Options {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  raw?: boolean;
}

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  const isChild = path.startsWith("/child/");
  const token = isChild ? getChildToken() : getParentToken();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(BASE + path, {
    method: options.method ?? (options.body !== undefined ? "POST" : "GET"),
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });
  if (response.status === 204) return undefined as T;

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const err = data?.error ?? { code: "http_error", message: "Something went wrong. Please try again." };
    if (response.status === 401 && token) {
      if (isChild) setChildToken(null);
      else setParentToken(null);
    }
    throw new ApiError(response.status, err.code, err.message);
  }
  return data as T;
}

export function messageOf(err: unknown): string {
  return err instanceof Error ? err.message : "Something went wrong.";
}
