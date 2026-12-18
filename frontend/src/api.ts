import type { AlertPage, ApiErrorBody, Dataset, Experiments, InputReport, ModelInfo, Run } from "./types";

export class ApiError extends Error {
  constructor(public status: number, public body: ApiErrorBody) { super(body.message); }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    throw new ApiError(0, { code: "unreachable", message: "Cannot reach the backend. Is it running on port 8000?" });
  }
  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    throw new ApiError(response.status, data?.error ?? { code: "error", message: `HTTP ${response.status}` });
  }
  return data as T;
}

const form = (fields: Record<string, string | Blob | undefined>) => {
  const body = new FormData();
  for (const [k, v] of Object.entries(fields)) if (v !== undefined) body.append(k, v);
  return { method: "POST", body };
};

export const api = {
  health: () => call<{ status: string; model_loaded: boolean; model_error: string | null; version: string }>("/api/health"),
  datasets: () => call<Dataset[]>("/api/datasets"),
  model: () => call<ModelInfo>("/api/model"),
  experiments: () => call<Experiments>("/api/experiments"),
  runs: () => call<Run[]>("/api/runs"),
  run: (id: string) => call<Run>(`/api/runs/${id}`),
  alerts: (id: string, params: Record<string, string | number | undefined>) => {
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "") q.set(k, String(v));
    return call<AlertPage>(`/api/runs/${id}/alerts?${q}`);
  },
  alert: (runId: string, id: string) => call<import("./types").Alert>(`/api/runs/${runId}/alerts/${id}`),
  validate: (file: File, dataset_id: string) => call<InputReport>("/api/validate", form({ file, dataset_id })),
  analyze: (file: File, dataset_id: string) => call<Run>("/api/analyze", form({ file, dataset_id })),
  replay: (dataset_id: string, rows_per_second: number, batch_rows: number, file?: File) =>
    call<Run>("/api/replay", form({
      dataset_id, rows_per_second: String(rows_per_second), batch_rows: String(batch_rows),
      use_sample: file ? "false" : "true", file,
    })),
  cancel: (id: string) => call<{ cancelling: boolean }>(`/api/runs/${id}/cancel`, { method: "POST" }),
};
