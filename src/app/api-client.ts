export type ApiUser = { id: number; conta_id: string; nome: string; email: string; perfil: string };
type TokenPair = { access: string; refresh: string; token_type?: string; expires_in?: number };

const API_ROOT = (process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api").replace(/\/$/, "");
const ACCESS_KEY = "liverpoll-access-token";
const REFRESH_KEY = "liverpoll-refresh-token";

export function getAccessToken() {
  return typeof window === "undefined" ? null : window.localStorage.getItem(ACCESS_KEY);
}

export function saveTokens(tokens: TokenPair) {
  window.localStorage.setItem(ACCESS_KEY, tokens.access);
  window.localStorage.setItem(REFRESH_KEY, tokens.refresh);
}

export function clearTokens() {
  window.localStorage.removeItem(ACCESS_KEY);
  window.localStorage.removeItem(REFRESH_KEY);
}

async function readError(response: Response) {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") return body.detail;
    return Object.values(body).flat().filter(value => typeof value === "string").join(" ") || `Erro HTTP ${response.status}`;
  } catch {
    return `Erro HTTP ${response.status}`;
  }
}

async function refreshTokens(): Promise<boolean> {
  const refresh = window.localStorage.getItem(REFRESH_KEY);
  if (!refresh) return false;
  try {
    const response = await fetch(`${API_ROOT}/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    });
    if (!response.ok) return false;
    saveTokens(await response.json() as TokenPair);
    return true;
  } catch {
    return false;
  }
}

export async function apiRequest<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const access = getAccessToken();
  if (access) headers.set("Authorization", `Bearer ${access}`);
  let response: Response;
  try {
    response = await fetch(`${API_ROOT}${path.startsWith("/") ? path : `/${path}`}`, {
      ...init,
      cache: init.cache ?? "no-store",
      headers,
    });
  } catch {
    throw new Error("Não foi possível acessar a API. Confira se o Django está rodando em http://127.0.0.1:8000.");
  }
  if (response.status === 401 && retry && await refreshTokens()) return apiRequest<T>(path, init, false);
  if (!response.ok) throw new Error(await readError(response));
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export async function apiLogin(email: string, password: string) {
  const response = await fetch(`${API_ROOT}/auth/login/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) throw new Error(await readError(response));
  const result = await response.json() as TokenPair & { user: ApiUser };
  saveTokens(result);
  return result.user;
}
