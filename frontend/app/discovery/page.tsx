"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { LicenseBadge } from "@/components/ui";

const TASK_TONE: Record<string, string> = {
  queued: "text-amber-300 border-amber-500/40",
  running: "text-sky-300 border-sky-500/40",
  succeeded: "text-green-300 border-green-500/40",
  failed: "text-red-300 border-red-500/40",
  retrying: "text-amber-300 border-amber-500/40",
  canceled: "text-gray-400 border-edge",
};

export default function DiscoveryPage() {
  const [providers, setProviders] = useState<{ provider_id: string; name: string }[]>([]);
  const [provider, setProvider] = useState("sample");
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [notice, setNotice] = useState<{ id: string; text: string; tone: string } | null>(null);
  const [tasks, setTasks] = useState<any[]>([]);
  const [clicked, setClicked] = useState<Record<string, boolean>>({});

  // providers once
  useEffect(() => {
    api.providers().then((p) => {
      setProviders(p);
      if (p.length && !p.find((x) => x.provider_id === provider)) setProvider(p[0].provider_id);
    }).catch((e) => setErr(String(e)));
  }, []); // eslint-disable-line

  // poll tasks so the queue/progress is live (fixes "stuck at 25%" = stale snapshot)
  useEffect(() => {
    let alive = true;
    const load = () =>
      api.tasks().then((r) => { if (alive) setTasks(r.items); }).catch(() => {});
    load();
    const iv = setInterval(load, 2500);
    return () => { alive = false; clearInterval(iv); };
  }, []);

  const search = async () => {
    setLoading(true); setErr(""); setNotice(null); setClicked({});
    try {
      const r = await api.discoverySearch(provider, query);
      setResults(r.results);
    } catch (e) {
      setErr(String(e));
    } finally {
      setLoading(false);
    }
  };

  const doImport = async (r: any) => {
    setClicked((c) => ({ ...c, [r.external_id]: true }));
    try {
      const res = await api.discoveryImport(provider, r.external_id);
      const tone =
        res.action === "auto_import" || res.action === "already_queued" || res.action === "already_imported"
          ? "text-green-300"
          : res.action === "blocked"
          ? "text-red-300"
          : "text-amber-300";
      const map: Record<string, string> = {
        auto_import: "已加入导入队列",
        already_queued: "已在队列中（未重复创建）",
        already_imported: "该资产已导入过",
        manual_review: "许可证/下载需人工审核",
        blocked: "许可证禁止采集",
      };
      setNotice({ id: r.external_id, text: `${r.name || r.external_id}：${map[res.action] || res.action}`, tone });
      api.tasks().then((x) => setTasks(x.items)).catch(() => {});
    } catch (e) {
      setNotice({ id: r.external_id, text: `${r.name || r.external_id}：导入失败 ${String(e)}`, tone: "text-red-300" });
    }
  };

  const taskFor = (external_id: string) =>
    tasks.find((t) => t.type === "asset_import" && t.payload && t.payload.external_id === external_id);

  const importTasks = tasks.filter((t) => t.type === "asset_import").slice(0, 12);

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
      {notice && <div className={`card p-3 text-sm ${notice.tone}`}>{notice.text}</div>}

      {results.length > 0 && (
        <div className="card divide-y divide-edge">
          {results.map((r) => {
            const t = taskFor(r.external_id);
            const st = t?.status;
            let label = r.decision === "auto_import" ? "Import" : r.decision === "manual_review" ? "Request review" : "Blocked";
            let disabled = r.decision === "blocked";
            let cls = r.decision === "auto_import" ? "border-green-500/50 text-green-300" : "";
            if (st === "queued" || (clicked[r.external_id] && !st)) { label = "Queued…"; disabled = true; cls = "border-amber-500/50 text-amber-300"; }
            else if (st === "running") { label = `Importing ${t.progress}%…`; disabled = true; cls = "border-sky-500/50 text-sky-300"; }
            else if (st === "succeeded") { label = "Imported ✓"; disabled = true; cls = "border-green-500/60 text-green-300"; }
            else if (st === "failed") { label = "Retry"; disabled = false; cls = "border-red-500/50 text-red-300"; }
            return (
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
                <button className={`btn ${cls}`} onClick={() => doImport(r)} disabled={disabled}>{label}</button>
              </div>
            );
          })}
        </div>
      )}

      <div className="card p-4">
        <div className="flex items-center justify-between mb-2">
          <div className="text-sm font-medium">Recent import tasks</div>
          <span className="text-[11px] text-gray-500">auto-refresh every 2.5s</span>
        </div>
        {importTasks.length === 0 && <div className="text-sm text-gray-500">No import tasks yet.</div>}
        <div className="space-y-2">
          {importTasks.map((t) => {
            const p = t.payload || {};
            const name = p.name || p.external_id || t.id.slice(0, 8);
            const prov = p.provider_id || "";
            return (
              <div key={t.id} className="flex items-center gap-2 text-xs">
                <span className="badge border-edge text-gray-300 flex-shrink-0">{prov || t.type}</span>
                <span className="w-40 truncate text-gray-200" title={name}>{name}</span>
                <span className={`badge ${TASK_TONE[t.status] || "border-edge text-gray-300"} flex-shrink-0`}>{t.status}</span>
                <div className="flex-1 bg-ink rounded h-1.5 overflow-hidden">
                  <div className={`h-1.5 ${t.status === "failed" ? "bg-red-500" : t.status === "succeeded" ? "bg-green-500" : "bg-sky-500"}`} style={{ width: `${t.progress}%` }} />
                </div>
                <span className="w-9 text-right text-gray-500">{t.progress}%</span>
                {t.error && <span className="text-red-300 truncate max-w-[240px]" title={t.error}>{t.error.slice(0, 60)}</span>}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
