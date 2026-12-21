import type { CleaningRun, ClusterStatus, NeighborhoodAnalytics, Overview, Reading, Sensor } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

export const api = {
  overview: () => get<Overview>("/stats/overview"),
  sensors: () => get<{ items: Sensor[] }>("/sensors"),
  readings: (params: { neighborhood: string; day: string; sensor_id?: string; from?: string; to?: string }) => {
    const q = new URLSearchParams();
    q.set("neighborhood", params.neighborhood);
    q.set("day", params.day);
    if (params.sensor_id) q.set("sensor_id", params.sensor_id);
    if (params.from) q.set("from", params.from);
    if (params.to) q.set("to", params.to);
    return get<{ items: Reading[] }>(`/readings?${q.toString()}`);
  },
  neighborhoodAnalytics: (day: string) =>
    get<{ items: NeighborhoodAnalytics[] }>(`/analytics/neighborhoods?day=${encodeURIComponent(day)}`),
  qualityRuns: (limit = 20) => get<{ items: CleaningRun[] }>(`/quality/runs?limit=${limit}`),
  clusterStatus: () => get<ClusterStatus>("/cluster/status"),
};

export { API_BASE };
