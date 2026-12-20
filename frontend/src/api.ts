import type {
  DriftData,
  FilterOptions,
  Health,
  JobQuery,
  JobsPage,
  ModelsData,
  OverviewData,
  PredictBody,
  PredictResponse,
  SkillsData,
  SyncStatus,
  TrendsData,
} from "./types";

const BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ?? "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, init);
  } catch {
    throw new ApiError("Cannot reach the API. If this is the online demo, its free server may still be waking up (about a minute). Otherwise start the backend with .\\scripts\\dev.ps1.", 0);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") {
        message = body.detail;
      } else if (Array.isArray(body?.detail)) {
        message = body.detail.map((item: { msg?: string }) => item.msg ?? "invalid value").join("; ");
      }
    } catch {
      // the body was not JSON: keep the generic message
    }
    throw new ApiError(message, response.status);
  }
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError("The server did not answer with data yet (it may still be waking up).", 0);
  }
}

function toQuery(query: JobQuery): string {
  const params = new URLSearchParams();
  if (query.q.trim()) params.set("q", query.q.trim());
  if (query.source) params.set("source", query.source);
  if (query.family) params.set("family", query.family);
  if (query.skill) params.set("skill", query.skill);
  if (query.remote !== null) params.set("remote", String(query.remote));
  params.set("limit", String(query.limit));
  params.set("offset", String(query.offset));
  return params.toString();
}

export const api = {
  health: () => request<Health>("/api/health"),
  overview: () => request<OverviewData>("/api/analytics/overview"),
  skills: () => request<SkillsData>("/api/analytics/skills"),
  trends: () => request<TrendsData>("/api/analytics/trends"),
  jobFilters: () => request<FilterOptions>("/api/jobs/filters"),
  jobs: (query: JobQuery) => request<JobsPage>(`/api/jobs?${toQuery(query)}`),
  models: () => request<ModelsData>("/api/models"),
  syncStatus: () => request<SyncStatus>("/api/sync/status"),
  drift: () => request<DriftData>("/api/drift"),
  predict: (body: PredictBody) =>
    request<PredictResponse>("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
};