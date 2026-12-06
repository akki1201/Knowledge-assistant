// The access token lives only in memory (never localStorage), so XSS cannot steal a long-lived credential.
// The refresh token is an httpOnly cookie managed by the server.
let accessToken = null;
let refreshInFlight = null;
let onSessionExpired = () => {};

export const setAccessToken = (token) => {
  accessToken = token;
};
export const setSessionExpiredHandler = (handler) => {
  onSessionExpired = handler;
};

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }

  static async fromResponse(response) {
    const data = await response.json().catch(() => ({}));
    return new ApiError(response.status, extractMessage(data) ?? "Something went wrong. Please try again.");
  }
}

function extractMessage(data) {
  if (typeof data?.detail === "string") return data.detail;
  const first = Object.values(data ?? {})[0];
  if (Array.isArray(first)) return first[0];
  return typeof first === "string" ? first : null;
}

// Concurrent 401s share a single refresh request (refresh tokens rotate, so parallel calls would fail).
export function refreshAccessToken() {
  refreshInFlight ??= fetch("/api/auth/refresh/", { method: "POST", credentials: "same-origin", signal: AbortSignal.timeout(10_000) })
    .then(async (response) => {
      if (!response.ok) throw await ApiError.fromResponse(response);
      accessToken = (await response.json()).access;
      return accessToken;
    })
    .finally(() => {
      refreshInFlight = null;
    });
  return refreshInFlight;
}

export async function apiFetch(path, { body, headers, retry = true, ...init } = {}) {
  const isForm = body instanceof FormData;
  const response = await fetch(`/api${path}`, {
    ...init,
    credentials: "same-origin",
    headers: {
      ...(body && !isForm && { "Content-Type": "application/json" }),
      ...(accessToken && { Authorization: `Bearer ${accessToken}` }),
      ...headers,
    },
    body: body && !isForm ? JSON.stringify(body) : body,
  });

  if (response.status === 401 && retry && !path.startsWith("/auth/")) {
    try {
      await refreshAccessToken();
    } catch {
      onSessionExpired();
      throw new ApiError(401, "Your session expired. Please sign in again.");
    }
    return apiFetch(path, { body, headers, retry: false, ...init });
  }
  if (!response.ok) throw await ApiError.fromResponse(response);
  return response;
}

export async function apiJson(path, options) {
  const response = await apiFetch(path, options);
  return response.status === 204 ? null : response.json();
}
