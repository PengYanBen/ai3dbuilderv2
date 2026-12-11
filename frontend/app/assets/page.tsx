"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { fmtBytes, LicenseBadge } from "@/components/ui";
import type { AssetSummary } from "@/types";

export default function AssetsPage() {
  const [items, setItems] = useState<AssetSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState("");
  const [view, setView] = useState<"grid" | "list">("grid");
  const [search, setSearch] = useState("");
  const [licenseGroup, setLicenseGroup] = useState("");
  const [format, setFormat] = useState("");
  const [sort, setSort] = useState("created_at");

  const params = useMemo(
    () => ({ search, license_group: licenseGroup, file_format: format, sort, limit: 100 }),
    [search, licenseGroup, format, sort]
  );

  useEffect(() => {
    setLoading(true);
    api
      .listAssets(params)
      .then((r) => {
        setItems(r.items);
        setTotal(r.total);
        setErr("");
      })
      .catch((e) => setErr(String(e)))
      .finally(() => setLoading(false));
  }, [params]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-semibold">Asset Browser</h1>
          <p className="text-sm text-gray-400">{total} assets</p>
        </div>
        <div className="flex items-center gap-2">
          <button className={`btn ${view === "grid" ? "border-accent" : ""}`} onClick={() => setView("grid")}>Grid</button>
          <button className={`btn ${view === "list" ? "border-accent" : ""}`} onClick={() => setView("list")}>List</button>
        </div>
      </div>

      <div className="card p-3 flex flex-wrap items-center gap-2">
        <input className="input flex-1 min-w-[180px]" placeholder="Search name…" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="input" value={licenseGroup} onChange={(e) => setLicenseGroup(e.target.value)}>
          <option value="">All licenses</option>
          <option value="A">A · Commercial</option>
          <option value="B">B · Non-Commercial</option>
          <option value="C">C · Special</option>
          <option value="D">D · Unknown</option>
          <option value="E">E · Forbidden</option>
        </select>
        <select className="input" value={format} onChange={(e) => setFormat(e.target.value)}>
          <option value="">All formats</option>
          {["glb", "gltf", "obj", "stl", "ply"].map((f) => <option key={f} value={f}>{f.toUpperCase()}</option>)}
        </select>
        <select className="input" value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="created_at">Newest</option>
          <option value="name">Name</option>
          <option value="triangle_count">Triangles</option>
        </select>
      </div>

      {err && <div className="card p-4 text-red-300 text-sm">Backend error: {err}</div>}
      {loading && <div className="text-sm text-gray-400">Loading…</div>}
      {!loading && items.length === 0 && !err && (
        <div className="card p-8 text-center text-gray-400 text-sm">
          No assets yet. <Link href="/discovery" className="text-accent hover:underline">Go to Discovery →</Link>
        </div>
      )}

      {view === "grid" ? (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {items.map((a) => (
            <Link href={`/assets/${a.id}`} key={a.id} className="card overflow-hidden hover:border-accent transition group">
              <div className="h-40 bg-ink flex items-center justify-center overflow-hidden">
                {a.thumbnail_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={a.thumbnail_url} alt={a.name} className="object-contain h-full w-full" />
                ) : (
                  <span className="text-gray-600 text-xs">no preview</span>
                )}
              </div>
              <div className="p-3 space-y-2">
                <div className="font-medium text-sm truncate">{a.name}</div>
                <div className="flex items-center gap-2 text-xs text-gray-400">
                  <span>{a.category || "—"}</span>
                  <span>·</span>
                  <span>{(a.triangle_count ?? 0).toLocaleString()} tri</span>
                  <span>·</span>
                  <span>{a.file_format.toUpperCase()}</span>
                </div>
                <div className="flex items-center justify-between">
                  <LicenseBadge group={a.license_group} spdx={a.license_spdx} />
                  <span className="text-xs text-gray-500">{a.source_provider || ""}</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      ) : (
        <div className="card divide-y divide-edge">
          {items.map((a) => (
            <Link href={`/assets/${a.id}`} key={a.id} className="flex items-center gap-3 p-3 hover:bg-white/5">
              <div className="w-12 h-12 bg-ink rounded overflow-hidden flex items-center justify-center">
                {a.thumbnail_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={a.thumbnail_url} alt={a.name} className="object-contain w-full h-full" />
                ) : null}
              </div>
              <div className="flex-1 min-w-0">
                <div className="text-sm truncate">{a.name}</div>
                <div className="text-xs text-gray-400">{a.category || "—"} · {a.file_format.toUpperCase()} · {(a.triangle_count ?? 0).toLocaleString()} tri · {fmtBytes(a.file_size)}</div>
              </div>
              <LicenseBadge group={a.license_group} spdx={a.license_spdx} />
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
