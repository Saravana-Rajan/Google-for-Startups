/**
 * Aanya frontend → backend HTTP client.
 *
 * - Reads `NEXT_PUBLIC_API_URL` (defaults to http://localhost:8000).
 * - Provides typed `apiGet`, `apiPost`, `apiPut`, `apiDelete`, `apiUpload`.
 * - Throws a typed `ApiError` carrying status + message + parsed body.
 * - Uses native `fetch` (works in browser and Next.js server components).
 */

export const API_BASE_URL: string =
  (typeof process !== "undefined" && process.env.NEXT_PUBLIC_API_URL) ||
  "http://localhost:8000";

export const USE_MOCK: boolean =
  (typeof process !== "undefined" &&
    process.env.NEXT_PUBLIC_USE_MOCK === "true") ||
  false;

export class ApiError extends Error {
  readonly status: number;
  readonly body: unknown;

  constructor(status: number, message: string, body?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

interface RequestOptions {
  signal?: AbortSignal;
  headers?: Record<string, string>;
  /**
   * If true, returns `null` instead of throwing on network failure. Useful for
   * "graceful degradation" pages that fall back to mock data.
   */
  silent?: boolean;
}

function joinUrl(base: string, path: string): string {
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  if (!path.startsWith("/")) path = "/" + path;
  return base.replace(/\/+$/, "") + path;
}

async function parseBody(res: Response): Promise<unknown> {
  const ct = res.headers.get("content-type") ?? "";
  if (ct.includes("application/json")) {
    try {
      return await res.json();
    } catch {
      return null;
    }
  }
  try {
    return await res.text();
  } catch {
    return null;
  }
}

function extractMessage(body: unknown, fallback: string): string {
  if (body && typeof body === "object") {
    const b = body as Record<string, unknown>;
    if (typeof b.detail === "string") return b.detail;
    if (typeof b.message === "string") return b.message;
    if (typeof b.error === "string") return b.error;
  }
  if (typeof body === "string" && body.length > 0 && body.length < 500) {
    return body;
  }
  return fallback;
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  options: RequestOptions = {}
): Promise<T> {
  const url = joinUrl(API_BASE_URL, path);
  const init: RequestInit = {
    method,
    signal: options.signal,
    headers: {
      Accept: "application/json",
      ...(body !== undefined && !(body instanceof FormData)
        ? { "Content-Type": "application/json" }
        : {}),
      ...(options.headers ?? {}),
    },
    cache: "no-store",
  };
  if (body !== undefined) {
    init.body = body instanceof FormData ? body : JSON.stringify(body);
  }

  let res: Response;
  try {
    res = await fetch(url, init);
  } catch (err) {
    const message = err instanceof Error ? err.message : "Network error";
    throw new ApiError(0, `Could not reach ${url}: ${message}`);
  }

  const parsed = await parseBody(res);

  if (!res.ok) {
    throw new ApiError(
      res.status,
      extractMessage(parsed, `${method} ${path} failed (${res.status})`),
      parsed
    );
  }

  return parsed as T;
}

export function apiGet<T>(path: string, options?: RequestOptions): Promise<T> {
  return request<T>("GET", path, undefined, options);
}

export function apiPost<T>(
  path: string,
  body?: unknown,
  options?: RequestOptions
): Promise<T> {
  return request<T>("POST", path, body, options);
}

export function apiPut<T>(
  path: string,
  body?: unknown,
  options?: RequestOptions
): Promise<T> {
  return request<T>("PUT", path, body, options);
}

export function apiDelete<T = void>(
  path: string,
  options?: RequestOptions
): Promise<T> {
  return request<T>("DELETE", path, undefined, options);
}

export async function apiUpload<T>(
  path: string,
  file: File,
  fieldName: string = "file",
  extraFields: Record<string, string> = {}
): Promise<T> {
  const fd = new FormData();
  fd.append(fieldName, file);
  for (const [k, v] of Object.entries(extraFields)) {
    fd.append(k, v);
  }
  return request<T>("POST", path, fd);
}

/**
 * Lightweight liveness probe. Returns true if the API root responds with any
 * 2xx within ~2 seconds. Used by pages to decide whether to show the
 * "API unreachable" banner and fall back to mock data.
 */
export async function pingApi(timeoutMs: number = 2000): Promise<boolean> {
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(joinUrl(API_BASE_URL, "/api/health"), {
      method: "GET",
      signal: controller.signal,
      cache: "no-store",
    });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(t);
  }
}
