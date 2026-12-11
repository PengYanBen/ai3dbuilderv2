"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { BarList, fmtBytes, LicenseBadge, StatCard } from "@/components/ui";

export default function DashboardPage() {
  const [stats, setStats] = useState<any>(null);
  const [storage, setStorage] = useState<any>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api.statistics().then(setStats).catch((e) => setErr(String(e)));
    api.storage().then(setStorage).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Dashboard</h1>
        <p className="text-sm text-gray-400">Overview of your local 3D asset library.</p>
      </div>

      {err && (
        <div className="card p-4 text-red-300 text-sm">
          Backend not reachable: {err}. Make sure the API is running on :8000.
        </div>
      )}

      {stats && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <StatCard label="Total Assets" value={stats.total_assets} />
            <StatCard label="Commercial" value={stats.commercial_assets} hint="license group A" />
            <StatCard label="Non-Commercial" value={stats.non_commercial_assets} hint="license group B" />
            <StatCard label="Unknown License" value={stats.unknown_license_assets} hint="groups D/E" />
            <StatCard label="Pending Analysis" value={stats.pending_analysis} />
            <StatCard label="Analysis Failed" value={stats.analysis_failed} />
            <StatCard label="Total Storage" value={fmtBytes(storage?.total_bytes)} hint={storage?.data_dir} />
            <StatCard label="Assets by Category" value={Object.keys(stats.assets_by_category || {}).length} />
          </div>

          <div className="grid md:grid-cols-3 gap-4">
            <div className="card p-4">
              <div className="text-sm font-medium mb-3">Assets by Category</div>
              <BarList data={stats.assets_by_category || {}} />
            </div>
            <div className="card p-4">
              <div className="text-sm font-medium mb-3">Assets by Provider</div>
              <BarList data={stats.assets_by_provider || {}} color="#43c98b" />
            </div>
            <div className="card p-4">
              <div className="text-sm font-medium mb-3">Assets by License Group</div>
              <BarList data={stats.assets_by_license_group || {}} color="#e0a54a" />
            </div>
          </div>

          <div className="card p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="text-sm font-medium">Recent Imports</div>
              <Link href="/assets" className="text-xs text-accent hover:underline">View all →</Link>
            </div>
            {(stats.recent_imports || []).length === 0 && (
              <div className="text-sm text-gray-500">No assets yet. Go to Discovery to collect models.</div>
            )}
            <div className="divide-y divide-edge">
              {(stats.recent_imports || []).map((r: any) => (
                <Link href={`/assets/${r.id}`} key={r.id} className="flex items-center gap-3 py-2 hover:bg-white/5 px-2 rounded">
                  <span className="text-sm flex-1 truncate">{r.name}</span>
                  <span className="text-xs text-gray-400">{r.category || "—"}</span>
                  <span className="badge border-edge text-gray-300">{r.status}</span>
                </Link>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
