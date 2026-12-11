"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { LicenseBadge } from "@/components/ui";

export default function DiscoveryPage() {
  const [providers, setProviders] = useState<{ provider_id: string; name: string }[]>([]);
  const [provider, setProvider] = useState("sample");
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [importMsg, setImportMsg] = useState<any>(null);
  const [tasks, setTasks] = useState<any[]>([]);

  useEffect(() => {
    api.providers().then((p) => {
      setProviders(p);
      if (p.length && !p.find((x) => x.provider_id === provider)) setProvider(p[0].provider_id);
    }).catch((e) => setErr(String(e)));
    api.tasks().then((r) => setTasks(r.items)).catch(() => {});
  }, []); // eslint-disable-line

  const search = async () => {
    setLoading(true); setErr(""); setImportMsg(null);
    try {
      const r = await api.discoverySearch(provider, query);
      setResults(r.results);
    } catch (e) {
      setErr(String(e));
    } finally {
      setLoading(false);
    }
  };

  const doImport = async (external_id: string) => {
    try {
      const res = await api.discoveryImport(provider, external_id);
      setImportMsg({ external_id, ...res });
      api.tasks().then((r) => setTasks(r.items)).catch(() => {});
    } catch (e) {
      setImportMsg({ external_id, action: "error", message: String(e) });
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Resource Discovery</h1>
        <p className="text-sm text-gray-400">Search configured providers, verify license, and import into the library.</p>
      </div>

      <div className="card p-3 flex flex-wrap items-center gap-2">
        <select className="input" value={provider} onChange={(e) => setProvider(e.target.value)}>
          {providers.map((p) => <option key={p.provider_id} value={p.provider_id}>{p.name} ({p.provider_id})</option>)}
        </select>
        <input className="input flex-1 min-w-[200px]" placeholder="keyword e.g. building, rock, chair…" value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => e.key === "Enter" && search()} />
        <button className="btn-primary" onClick={search} disabled={loading}>{loading ? "Searching…" : "Search"}</button>
      </div>

      {err && <div className="card p-4 text-red-300 text-sm">Search error: {err}</div>}
      {importMsg && (
        <div className={`card p-3 text-sm ${importMsg.action === "auto_import" ? "text-green-300" : importMsg.action === "error" || importMsg.action === "blocked" ? "text-red-300" : "text-amber-300"}`}>
          {importMsg.external_id}: <b>{importMsg.action}</b>{importMsg.reason ? ` — ${importMsg.reason}` : ""}{importMsg.task_id ? ` (task ${importMsg.task_id.slice(0, 8)} queued)` : ""}{importMsg.message ? ` — ${importMsg.message}` : ""}
        </div>
      )}

      {results.length > 0 && (
        <div className="card divide-y divide-edge">
          {results.map((r) => (
            <div key={r.external_id} className="flex items-center gap-3 p-3">
              <div className="w-14 h-14 bg-ink rounded overflow-hidden flex items-center justify-center flex-shrink-0">
                {r.thumbnail_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={r.thumbnail_url} alt={r.name} className="object-cover w-full h-full" />
                ) : <span className="text-[10px] text-gray-600">no img</span>}
              </div>
              <div className="flex-1 min-w-0">
                <div className="text-sm truncate">{r.name}</div>
                <div className="text-xs text-gray-400">{r.author || "—"} · {r.external_id}</div>
                <div className="flex items-center gap-2 mt-1">
                  <LicenseBadge group={r.license?.group} spdx={r.license?.spdx_id} />
                  <span className="text-[11px] text-gray-500">decision: {r.decision}</span>
                </div>
              </div>
              <button
                className={`btn ${r.decision === "auto_import" ? "border-green-500/50 text-green-300" : ""}`}
                onClick={() => doImport(r.external_id)}
                disabled={r.decision === "blocked"}
              >
                {r.decision === "auto_import" ? "Import" : r.decision === "manual_review" ? "Request review" : "Blocked"}
              </button>
            </div>
          ))}
        </div>
      )}

      <div className="card p-4">
        <div className="text-sm font-medium mb-2">Recent import tasks</div>
        {tasks.length === 0 && <div className="text-sm text-gray-500">No tasks yet.</div>}
        <div className="space-y-1">
          {tasks.slice(0, 10).map((t) => (
            <div key={t.id} className="flex items-center gap-2 text-xs">
              <span className="badge border-edge text-gray-300">{t.type}</span>
              <span className={t.status === "succeeded" ? "text-green-300" : t.status === "failed" ? "text-red-300" : "text-amber-300"}>{t.status}</span>
              <span className="text-gray-500">{t.progress}%</span>
              {t.error && <span className="text-red-300 truncate max-w-[300px]">{t.error.slice(0, 80)}</span>}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
