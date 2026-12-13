import type { DetectionResult, IngestionResult } from "../types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init);

  if (!response.ok) {
    const error = await response.json().catch(() => null);
    const detail = error?.detail;
    throw new Error(
      typeof detail === "string" ? detail
        : Array.isArray(detail) ? detail.map((item) => `${item.loc.at(-1)}: ${item.msg}`).join(". ")
        : `Request failed (${response.status})`
    );
  }
  return response.json() as Promise<T>;
}

function json(method: string, payload: unknown): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) };
}

export const api = {
  dashboard: <T>() => request<T>("/dashboard"),
  logs: <T>() => request<T>("/logs"),
  logFiles: <T>() => request<T>("/logs/files"),
  uploadLogs: (file: File, parserName: string) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<IngestionResult>(`/logs/upload?parser_name=${encodeURIComponent(parserName)}`, {
      method: "POST", body: formData
    });
  },
  runDetection: (model_type: string, mode: string) =>
    request<DetectionResult>("/detection/run", json("POST", { model_type, mode })),
  detectionSummary: <T>() => request<T>("/detection/summary"),
  alerts: <T>(query = "") => request<T>(`/alerts${query}`),
  alert: <T>(id: string | number) => request<T>(`/alerts/${id}`),
  updateAlert: (id: string | number, payload: Record<string, unknown>) =>
    request(`/alerts/${id}`, json("PATCH", payload)),
  timeline: <T>(id: string | number, windowMinutes: number) =>
    request<T>(`/alerts/${id}/timeline?window_minutes=${windowMinutes}`),
  missedAttacks: <T>() => request<T>("/analysis/missed-attacks"),
  datasets: <T>() => request<T>("/demo/datasets"),
  loadDataset: (name: string) => request<IngestionResult>(`/demo/load/${encodeURIComponent(name)}`, { method: "POST" })
};
