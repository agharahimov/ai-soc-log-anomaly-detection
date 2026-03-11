const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    ...init
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(errorText || `Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export const api = {
  dashboard: <T>() => request<T>("/dashboard"),
  logs: <T>() => request<T>("/logs"),
  logFiles: <T>() => request<T>("/logs/files"),
  uploadLogs: async (file: File, parserName: string) => {
    const formData = new FormData();
    formData.append("file", file);
    const response = await fetch(`${API_BASE}/logs/upload?parser_name=${parserName}`, {
      method: "POST",
      body: formData
    });
    if (!response.ok) {
      throw new Error(await response.text());
    }
    return response.json();
  },
  runDetection: (payload: {
    model_type: string;
    contamination: number;
    threshold: number;
    min_events: number;
  }) =>
    request("/detection/run", {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  detectionSummary: <T>() => request<T>("/detection/summary"),
  alerts: <T>(query = "") => request<T>(`/alerts${query}`),
  alert: <T>(id: string | number) => request<T>(`/alerts/${id}`),
  updateAlert: (id: string | number, payload: Record<string, unknown>) =>
    request(`/alerts/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload)
    }),
  timeline: <T>(id: string | number, windowMinutes: number) =>
    request<T>(`/alerts/${id}/timeline?window_minutes=${windowMinutes}`),
  missedAttacks: <T>() => request<T>("/analysis/missed-attacks"),
  datasets: <T>() => request<T>("/demo/datasets"),
  loadDataset: (name: string) =>
    request(`/demo/load/${encodeURIComponent(name)}`, {
      method: "POST"
    })
};
