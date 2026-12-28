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

export type Level = "N5" | "N4";

export type UnitSummary = { unit: number; level: Level; title_en: string; question_count: number };

export type GrammarPoint = {
  id: string;
  written: string;
  meaning_en: string;
  example_ja: string | null;
  example_en: string | null;
};

export type UnitDetail = UnitSummary & { note: string | null; grammar: GrammarPoint[] };

export type PracticeQuestion = {
  id: string;
  unit: number;
  level: Level;
  section: string;
  format: string;
  passage: string | null;
  stem: string;
  reading_kana: string | null;
  /** `index` is the stored position, which `answer_index` refers to. Display order is shuffled. */
  options: { index: number; text: string }[];
  answer_index: number;
  explanation: string;
  extra_example: { ja: string; en: string } | null;
};

export type UnitProgress = { unit: number; attempted: number; correct: number };

export const getUnits = (level: Level) => api<UnitSummary[]>(`/units?level=${level}`);

export const getUnit = (unit: number) => api<UnitDetail>(`/units/${unit}`);

export const getPracticeQuestions = (unit: number, signal?: AbortSignal) =>
  api<PracticeQuestion[]>(`/practice/questions?unit=${unit}`, { signal });

export const getUnitProgress = (deviceId: string, signal?: AbortSignal) =>
  api<UnitProgress[]>("/progress/units", { headers: { "X-Device-Id": deviceId }, signal });

export const postAttempt = (
  deviceId: string,
  attempt: { id: string; question_id: string; selected_index: number },
) =>
  api<{ is_correct: boolean }>("/attempts", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Device-Id": deviceId },
    body: JSON.stringify(attempt),
    keepalive: true, // still sent if the learner leaves the page right after answering
  });
