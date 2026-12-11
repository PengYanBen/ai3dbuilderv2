// Thin typed API client. Uses the Next.js rewrite proxy (/api, /files) which
// forwards to the backend (default http://localhost:8000).
import type { AssetDetail, AssetSummary, ComponentOut, LicenseOut } from "@/types";

async function j<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, { cache: "no-store", ...init });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
  return res.json() as Promise<T>;
}

export const api = {
  statistics: () => j<any>("/api/system/statistics"),
  storage: () => j<any>("/api/system/storage"),
  providers: () => j<{ provider_id: string; name: string }[]>("/api/providers"),
  licenses: () => j<LicenseOut[]>("/api/licenses"),

  listAssets: (params: Record<string, string | number | boolean | undefined> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") qs.set(k, String(v));
    });
    return j<{ items: AssetSummary[]; total: number; offset: number; limit: number }>(
      `/api/assets?${qs.toString()}`
    );
  },
  getAsset: (id: string) => j<AssetDetail>(`/api/assets/${id}`),
  getAnalysis: (id: string) => j<any>(`/api/assets/${id}/analysis`),
  getManifest: (id: string) => j<any>(`/api/assets/${id}/manifest`),
  reanalyze: (id: string) => j<any>(`/api/assets/${id}/reanalyze`, { method: "POST" }),
  patchTags: (id: string, body: { add: string[]; remove: string[] }) =>
    j<any>(`/api/assets/${id}/tags`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  discoverySearch: (provider_id: string, query: string, filters?: any) =>
    j<{ results: any[] }>("/api/discovery/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider_id, query, filters }),
    }),
  discoveryImport: (provider_id: string, external_id: string) =>
    j<any>("/api/discovery/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider_id, external_id }),
    }),
  tasks: () => j<{ items: any[]; total: number }>("/api/tasks?limit=50"),
};

export const fileUrl = (p?: string | null) => (p ? p : "");
