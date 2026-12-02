export class ApiError extends Error {
  public readonly status: number;
  public readonly payload: unknown;
  public readonly fieldErrors: Record<string, string>;

  constructor(
    message: string,
    status: number,
    payload: unknown = null,
    fieldErrors: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
    this.fieldErrors = fieldErrors;
  }
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/+$/, "");
const TOKEN_STORAGE_KEY = "examseat_access_token";

export function getStoredAuthToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredAuthToken(token: string | null): void {
  try {
    if (token) {
      window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage quota errors cleanly
  }
}

export function getApiBaseUrl(): string {
  return API_BASE_URL;
}

function extractErrorInfo(
  status: number,
  payload: unknown,
): { message: string; fieldErrors: Record<string, string> } {
  const fieldErrors: Record<string, string> = {};
  if (payload && typeof payload === "object" && "error" in payload) {
    const err = (
      payload as {
        error?: {
          message?: unknown;
          details?: {
            field_errors?: Record<string, unknown>;
            errors?: Array<{ field?: unknown; loc?: unknown[]; msg?: unknown }>;
          };
        };
      }
    ).error;

    if (err?.details?.field_errors && typeof err.details.field_errors === "object") {
      for (const [k, v] of Object.entries(err.details.field_errors)) {
        if (typeof v === "string" && v.trim()) {
          fieldErrors[k] = v.trim();
        }
      }
    }

    if (Array.isArray(err?.details?.errors)) {
      for (const item of err.details.errors) {
        const locField = Array.isArray(item.loc)
          ? item.loc.filter((part) => part !== "body" && part !== "query" && part !== "path").join(".")
          : "";
        const field = typeof item.field === "string" && item.field ? item.field : locField;
        const msg =
          typeof item.msg === "string"
            ? item.msg.replace(/^Value error,\s*/i, "").trim()
            : "";
        if (field && msg && !fieldErrors[field]) {
          fieldErrors[field] = msg;
        }
      }
    }

    const fieldMessages = Object.values(fieldErrors);
    if (
      err &&
      typeof err.message === "string" &&
      err.message.trim() &&
      !(err.message.trim() === "Request validation failed." && fieldMessages.length > 0)
    ) {
      return { message: err.message, fieldErrors };
    }
    if (fieldMessages.length > 0) {
      return { message: fieldMessages.join("; "), fieldErrors };
    }
    if (err && typeof err.message === "string" && err.message.trim()) {
      return { message: err.message, fieldErrors };
    }
  }
  return { message: `Request failed with status ${status}`, fieldErrors };
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timeoutMs = options.body instanceof FormData ? 30_000 : 10_000;
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);

  const isFormData = options.body instanceof FormData;
  const headers = new Headers(options.headers);
  if (!headers.has("Accept")) {
    headers.set("Accept", "application/json");
  }
  if (!isFormData && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const token = getStoredAuthToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers,
    });

    const contentType = response.headers.get("content-type") ?? "";
    const body = contentType.includes("application/json") ? await response.json() : await response.text();

    if (response.status === 401 && !path.startsWith("/api/v1/auth/login") && !path.startsWith("/api/v1/auth/bootstrap")) {
      window.dispatchEvent(new CustomEvent("examseat:unauthorized"));
    }

    if (!response.ok) {
      const { message, fieldErrors } = extractErrorInfo(response.status, body);
      throw new ApiError(message, response.status, body, fieldErrors);
    }

    return body as T;
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export async function apiDownloadBlob(path: string): Promise<{ blob: Blob; filename: string }> {
  const headers = new Headers();
  const token = getStoredAuthToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers,
  });
  if (response.status === 401) {
    window.dispatchEvent(new CustomEvent("examseat:unauthorized"));
  }
  if (!response.ok) {
    throw new ApiError(`Download failed with status ${response.status}`, response.status);
  }
  const disposition = response.headers.get("content-disposition") ?? "";
  const match = /filename="?([^";]+)"?/i.exec(disposition);
  const filename = match?.[1] ?? "export.xlsx";
  const blob = await response.blob();
  return { blob, filename };
}
