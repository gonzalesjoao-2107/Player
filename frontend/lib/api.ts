export type Me = {
  username: string;
  role: string;
  backup_notice_pending: boolean;
  csrf_token: string;
};

export class ApiError extends Error {
  constructor(public status: number, public code = "", public field = "", public detail = "") {
    super(`api ${status}`);
  }
}

export async function call<T>(path: string, init: RequestInit = {}, csrf?: string): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (csrf) headers["X-CSRF-Token"] = csrf;
  const res = await fetch(`/api${path}`, { ...init, headers, credentials: "same-origin" });
  if (!res.ok) {
    const { detail } = await res.json().catch(() => ({}));
    throw new ApiError(res.status, typeof detail === "string" ? detail : detail?.code, detail?.field);
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

export async function upload<T>(path: string, body: Blob, csrf: string, contentType = "application/zip"): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: "POST", body, credentials: "same-origin",
    headers: { "Content-Type": contentType, "X-CSRF-Token": csrf },
  });
  if (!res.ok) {
    const { detail } = await res.json().catch(() => ({}));
    throw new ApiError(res.status, typeof detail === "string" ? detail : detail?.code, detail?.field, detail?.detail);
  }
  return (await res.json()) as T;
}

export const api = {
  me: () => call<Me>("/auth/me"),
  login: (username: string, password: string) =>
    call<Me>("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  logout: (csrf: string) => call<void>("/auth/logout", { method: "POST" }, csrf),
  ackBackup: (csrf: string) => call<void>("/auth/backup-notice/ack", { method: "POST" }, csrf),
};
