"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import { fmtBytes, LicenseBadge } from "@/components/ui";
import ModelViewer from "@/components/viewer/ModelViewer";
import type { AssetDetail } from "@/types";

const TABS = ["Overview", "Geometry", "Components", "Materials", "Spatial", "Reconstruction", "License"] as const;
type Tab = (typeof TABS)[number];

export default function AssetDetailPage() {
  const params = useParams();
  const id = String(params.id);
  const [asset, setAsset] = useState<AssetDetail | null>(null);
  const [analysis, setAnalysis] = useState<any>(null);
  const [tab, setTab] = useState<Tab>("Overview");
  const [err, setErr] = useState("");
  const [wireframe, setWireframe] = useState(false);
  const [autoRotate, setAutoRotate] = useState(false);
  const [grid, setGrid] = useState(true);
  const [axes, setAxes] = useState(true);
  const [selected, setSelected] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = () => {
    api.getAsset(id).then(setAsset).catch((e) => setErr(String(e)));
    api.getAnalysis(id).then(setAnalysis).catch(() => setAnalysis(null));
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, [id]);

  const reanalyze = async () => {
    setBusy(true);
    try {
      await api.reanalyze(id);
      setTimeout(load, 1500);
    } finally {
      setBusy(false);
    }
  };

  if (err) return <div className="card p-4 text-red-300 text-sm">Error: {err}</div>;
  if (!asset) return <div className="text-sm text-gray-400">Loading…</div>;

  const detail = analysis?.detail;
  const gm = detail?.geometry_metrics;
  const sf = detail?.shape_features;
  const topo = detail?.topology;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <Link href="/assets" className="text-xs text-gray-400 hover:text-white">← Assets</Link>
          <h1 className="text-xl font-semibold">{asset.name}</h1>
          <div className="flex items-center gap-2 mt-1">
            <LicenseBadge group={asset.license?.group} spdx={asset.license?.spdx_id} />
            <span className="text-xs text-gray-400">{asset.category || "—"} · {asset.file_format.toUpperCase()} · {fmtBytes(asset.file_size)}</span>
            <span className="badge border-edge text-gray-300">{asset.status}</span>
          </div>
        </div>
        <button className="btn-primary" onClick={reanalyze} disabled={busy}>{busy ? "Re-analyzing…" : "Re-analyze"}</button>
      </div>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 space-y-3">
          {asset.preview_glb_url ? (
            <ModelViewer url={asset.preview_glb_url} wireframe={wireframe} showGrid={grid} showAxes={axes} autoRotate={autoRotate} highlightName={selected} />
          ) : (
            <div className="card h-[520px] flex items-center justify-center text-sm text-gray-400">No preview GLB available.</div>
          )}
          <div className="flex flex-wrap gap-2">
            <button className={`btn ${wireframe ? "border-accent" : ""}`} onClick={() => setWireframe(!wireframe)}>Wireframe</button>
            <button className={`btn ${grid ? "border-accent" : ""}`} onClick={() => setGrid(!grid)}>Grid</button>
            <button className={`btn ${axes ? "border-accent" : ""}`} onClick={() => setAxes(!axes)}>Axes</button>
            <button className={`btn ${autoRotate ? "border-accent" : ""}`} onClick={() => setAutoRotate(!autoRotate)}>Auto-rotate</button>
            {selected && <button className="btn" onClick={() => setSelected(null)}>Clear selection: {selected}</button>}
          </div>
        </div>

        <div className="card overflow-hidden">
          <div className="flex flex-wrap border-b border-edge">
            {TABS.map((t) => (
              <button key={t} onClick={() => setTab(t)} className={`px-3 py-2 text-xs ${tab === t ? "text-white border-b-2 border-accent" : "text-gray-400"}`}>{t}</button>
            ))}
          </div>
          <div className="p-4 text-sm space-y-2 max-h-[560px] overflow-auto">
            {tab === "Overview" && (
              <div className="space-y-1">
                <Row k="Format" v={asset.file_format.toUpperCase()} />
                <Row k="Size" v={fmtBytes(asset.file_size)} />
                <Row k="Triangles" v={(asset.triangle_count ?? 0).toLocaleString()} />
                <Row k="Unit" v={asset.unit} />
                <Row k="Coordinates" v={asset.coordinate_system} />
                <Row k="Provider" v={asset.source_provider} />
                <Row k="Author" v={asset.author} />
                <Row k="SHA-256" v={asset.file_hash_sha256} mono />
                <div className="pt-2 flex flex-wrap gap-1">
                  {asset.tags.map((t) => <span key={t.name} className="badge border-edge text-gray-300">{t.name}</span>)}
                </div>
              </div>
            )}
            {tab === "Geometry" && (gm ? (
              <div className="space-y-1">
                <Row k="Vertices" v={(gm.vertex_count ?? 0).toLocaleString()} />
                <Row k="Triangles" v={(gm.triangle_count ?? 0).toLocaleString()} />
                <Row k="Meshes" v={gm.mesh_count} />
                <Row k="Dimensions (m)" v={(gm.dimensions || []).map((d: number) => d.toFixed(2)).join(" × ")} />
                <Row k="Volume (m³)" v={gm.volume?.toFixed?.(4) ?? "—"} />
                <Row k="Surface (m²)" v={gm.surface_area?.toFixed?.(4) ?? "—"} />
                <Row k="Watertight" v={String(gm.watertight)} />
                <Row k="Manifold" v={String(gm.manifold)} />
                <Row k="Non-manifold edges" v={gm.non_manifold_edges} />
                <Row k="Open boundaries" v={gm.open_boundaries} />
                <div className="pt-2 text-xs text-gray-400">Primitive candidates: {(sf?.primitive_candidates || []).map((c: any) => `${c.primitive}(${Math.round(c.confidence * 100)}%)`).join(", ") || "—"}</div>
              </div>
            ) : <Muted text="No analysis yet." />)}
            {tab === "Components" && (
              asset.components.length ? asset.components.map((c) => (
                <button key={c.component_id} onClick={() => setSelected(c.object_name || null)} className={`w-full text-left p-2 rounded border ${selected === (c.object_name || null) ? "border-accent bg-accent/10" : "border-edge hover:bg-white/5"}`}>
                  <div className="flex items-center justify-between">
                    <span className="truncate">{c.object_name || c.component_id}</span>
                    <span className="badge border-edge text-gray-300">{c.semantic_role}</span>
                  </div>
                  <div className="text-xs text-gray-400 mt-1">{c.triangle_count.toLocaleString()} tri · conf {Math.round(c.confidence * 100)}%{c.dimensions ? ` · ${c.dimensions.map((d: number) => d.toFixed(2)).join("×")}` : ""}</div>
                </button>
              )) : <Muted text="No components." />
            )}
            {tab === "Materials" && (detail?.materials ? detail.materials.map((m: any) => (
              <div key={m.material_index} className="p-2 rounded border border-edge">
                <div className="flex items-center justify-between"><span>{m.name || `material ${m.material_index}`}</span>
                  <span className="w-4 h-4 rounded" style={{ background: m.base_color ? `rgba(${m.base_color.slice(0, 3).map((x: number) => Math.round(x * 255)).join(",")},1)` : "#444" }} />
                </div>
                <div className="text-xs text-gray-400">metallic {m.metallic ?? "—"} · roughness {m.roughness ?? "—"} · UV {m.uv_layers?.length ? m.uv_layers.join(",") : "none"}</div>
              </div>
            )) : <Muted text="No materials." />)}
            {tab === "Spatial" && (detail?.spatial_graph ? (
              <div className="space-y-1 text-xs">
                <div className="text-gray-400">{detail.spatial_graph.edges.length} relationships</div>
                {detail.spatial_graph.edges.slice(0, 60).map((e: any, i: number) => (
                  <div key={i} className="flex items-center gap-2">
                    <span className="text-gray-300">{e.source}</span>
                    <span className="badge border-edge text-accent">{e.relationship}</span>
                    <span className="text-gray-300">{e.target}</span>
                    <span className="text-gray-500">{Math.round(e.confidence * 100)}%</span>
                  </div>
                ))}
              </div>
            ) : <Muted text="No spatial graph." />)}
            {tab === "Reconstruction" && (detail?.reconstruction_profile ? (
              <div className="space-y-2 text-xs">
                <div><span className="text-gray-400">Main shape:</span> {detail.reconstruction_profile.shape_representation?.main_shape}</div>
                <div><span className="text-gray-400">Strategy:</span> {detail.reconstruction_profile.reconstruction_hints?.suggested_reconstruction_strategy}</div>
                <div><span className="text-gray-400">Low-poly budget:</span> {detail.reconstruction_profile.reconstruction_hints?.suggested_low_poly_budget} tri</div>
                <div><span className="text-gray-400">LOD levels:</span> {(detail.reconstruction_profile.reconstruction_hints?.suggested_lod_levels || []).join(", ")}</div>
                <pre className="bg-ink p-2 rounded overflow-auto text-[10px] text-gray-400 max-h-64">{JSON.stringify(detail.reconstruction_profile.reconstruction_hints, null, 2)}</pre>
              </div>
            ) : <Muted text="No reconstruction profile." />)}
            {tab === "License" && (asset.license ? (
              <div className="space-y-1">
                <Row k="Name" v={asset.license.license_name} />
                <Row k="SPDX" v={asset.license.spdx_id} />
                <Row k="Group" v={asset.license.group} />
                <Row k="Commercial" v={String(asset.license.commercial_use)} />
                <Row k="Attribution" v={String(asset.license.attribution_required)} />
                <Row k="Modification" v={String(asset.license.modification_allowed)} />
                <Row k="Share-alike" v={String(asset.license.share_alike_required)} />
                <Row k="Download perm." v={asset.license.download_permission} />
                <Row k="Verification" v={asset.license.verification_status} />
                <Row k="Evidence" v={asset.license.license_evidence} />
                {asset.license.license_url && <a href={asset.license.license_url} target="_blank" rel="noreferrer" className="text-accent text-xs hover:underline">license text →</a>}
                {asset.license.group !== "A" && (
                  <div className="mt-2 text-xs text-amber-300 border border-amber-500/30 bg-amber-500/10 rounded p-2">
                    ⚠ Not cleared for unrestricted commercial use. Review obligations before use.
                  </div>
                )}
              </div>
            ) : <Muted text="No license record." />)}
          </div>
        </div>
      </div>
    </div>
  );
}

function Row({ k, v, mono }: { k: string; v: any; mono?: boolean }) {
  return (
    <div className="flex justify-between gap-4">
      <span className="text-gray-400">{k}</span>
      <span className={`text-right break-all ${mono ? "font-mono text-[10px] text-gray-300" : ""}`}>{v ?? "—"}</span>
    </div>
  );
}
function Muted({ text }: { text: string }) {
  return <div className="text-gray-500 text-sm">{text}</div>;
}
