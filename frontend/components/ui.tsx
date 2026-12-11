"use client";

const GROUP_STYLE: Record<string, string> = {
  A: "border-green-500/40 text-green-300 bg-green-500/10",
  B: "border-amber-500/40 text-amber-300 bg-amber-500/10",
  C: "border-orange-500/40 text-orange-300 bg-orange-500/10",
  D: "border-gray-500/40 text-gray-300 bg-gray-500/10",
  E: "border-red-500/40 text-red-300 bg-red-500/10",
};

const GROUP_LABEL: Record<string, string> = {
  A: "Commercial OK",
  B: "Non-Commercial",
  C: "Special Terms",
  D: "Unknown",
  E: "Forbidden",
};

export function LicenseBadge({ group, spdx }: { group?: string | null; spdx?: string | null }) {
  const g = group || "D";
  return (
    <span className={`badge ${GROUP_STYLE[g] || GROUP_STYLE.D}`}>
      {g} · {spdx || GROUP_LABEL[g] || "Unknown"}
    </span>
  );
}

export function StatCard({ label, value, hint }: { label: string; value: any; hint?: string }) {
  return (
    <div className="card p-4">
      <div className="text-xs uppercase tracking-wide text-gray-400">{label}</div>
      <div className="text-2xl font-semibold mt-1">{value}</div>
      {hint && <div className="text-xs text-gray-500 mt-1">{hint}</div>}
    </div>
  );
}

export function BarList({ data, color = "#4f8cff" }: { data: Record<string, number>; color?: string }) {
  const entries = Object.entries(data || {}).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, v]) => v));
  if (!entries.length) return <div className="text-sm text-gray-500">No data yet.</div>;
  return (
    <div className="space-y-2">
      {entries.map(([k, v]) => (
        <div key={k} className="flex items-center gap-3 text-sm">
          <span className="w-32 truncate text-gray-300">{k || "—"}</span>
          <div className="flex-1 bg-ink rounded h-2 overflow-hidden">
            <div className="h-2 rounded" style={{ width: `${(v / max) * 100}%`, background: color }} />
          </div>
          <span className="w-8 text-right text-gray-400">{v}</span>
        </div>
      ))}
    </div>
  );
}

export function fmtBytes(n?: number | null): string {
  if (!n) return "0 B";
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  let x = n;
  while (x >= 1024 && i < u.length - 1) {
    x /= 1024;
    i++;
  }
  return `${x.toFixed(x < 10 && i > 0 ? 1 : 0)} ${u[i]}`;
}
