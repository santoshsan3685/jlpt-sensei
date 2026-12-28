export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, init);
  if (!res.ok) throw new ApiError(res.status, `API ${res.status} on ${path}`);
  return res.json() as Promise<T>;
}

export type Health = { status: "ok"; version: string };

export const getHealth = (signal?: AbortSignal) => api<Health>("/health", { signal });
