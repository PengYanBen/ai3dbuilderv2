"""Spatial relationship graph between components.

Relationships are derived from world-space bounding boxes with a configurable
up-axis (default Y, glTF convention). Each edge stores geometric evidence and
a confidence. This is a coarse-but-honest structural signal, not a claim of
physical connection.
"""
from __future__ import annotations

import numpy as np
import networkx as nx

ALGO = "bbox-heuristics@analysis-engine-1.0.0"

RELATIONS = ["ABOVE", "BELOW", "ATTACHED_TO", "EMBEDDED_IN", "INTERSECTS",
             "ADJACENT_TO", "ALIGNED_WITH", "CONTAINS", "SUPPORTS", "CONNECTED_TO"]


def _overlap_1d(a_min, a_max, b_min, b_max) -> float:
    return max(0.0, min(a_max, b_max) - max(a_min, b_min))


def _contains(outer, inner, eps=1e-6) -> bool:
    return all(outer[0][i] - eps <= inner[0][i] and inner[1][i] <= outer[1][i] + eps for i in range(3))


def analyze_spatial(components: list[dict], *, up_axis: int = 1, gap_ratio: float = 0.02) -> dict:
    if not components:
        return {"nodes": [], "edges": []}
    G = nx.DiGraph()
    idmap = {}
    for c in components:
        G.add_node(c["component_id"])
        idmap[c["component_id"]] = c

    def bbox(c):
        bb = c["bounding_box"]
        return np.array(bb["min"], float), np.array(bb["max"], float)

    edges = []
    n = len(components)
    for i in range(n):
        for j in range(i + 1, n):
            a = components[i]; b = components[j]
            amin, amax = bbox(a); bmin, bmax = bbox(b)
            diag = float(np.linalg.norm(np.maximum(amax, bmax) - np.minimum(amin, bmin))) or 1.0
            gap = diag * gap_ratio

            # 3D overlap volume
            ov = [ _overlap_1d(amin[k], amax[k], bmin[k], bmax[k]) for k in range(3) ]
            overlap_vol = ov[0]*ov[1]*ov[2]
            va = float(np.prod(np.maximum(amax-amin, 1e-9)))
            vb = float(np.prod(np.maximum(bmax-bmin, 1e-9)))

            # choose the dominant relationship (one per pair to keep graph clean)
            rel = None; conf = 0.0; ev = {}
            if _contains((amin, amax), (bmin, bmax)):
                rel, conf, ev = "CONTAINS", 0.8, {"overlap_frac_b": round(overlap_vol/max(vb,1e-9),3)}
            elif _contains((bmin, bmax), (amin, amax)):
                rel, conf, ev = "EMBEDDED_IN", 0.7, {"a_in_b": True}
            elif overlap_vol > 0:
                frac = overlap_vol / max(min(va, vb), 1e-9)
                if frac > 0.5 and _horizontal_overlap(amin, amax, bmin, bmax, up_axis) > 0:
                    rel, conf, ev = "INTERSECTS", round(min(0.9, 0.4+frac),3), {"overlap_frac": round(frac,3)}
                else:
                    rel, conf, ev = "ATTACHED_TO", round(min(0.8, 0.4+frac),3), {"overlap_frac": round(frac,3)}
            else:
                # vertical stacking on the up axis
                a_up, a_lo = amax[up_axis], amin[up_axis]
                b_up, b_lo = bmax[up_axis], bmin[up_axis]
                h_ov = _horizontal_overlap(amin, amax, bmin, bmax, up_axis)
                if h_ov > 0 and abs(a_lo - b_up) <= gap:
                    rel, conf, ev = "ABOVE", 0.55, {"vertical_gap": float(a_lo-b_up)}
                elif h_ov > 0 and abs(b_lo - a_up) <= gap:
                    rel, conf, ev = "BELOW", 0.55, {"vertical_gap": float(b_lo-a_up)}
                elif h_ov > 0:
                    rel, conf, ev = "ALIGNED_WITH", 0.4, {"horizontal_overlap": round(h_ov,3)}
                else:
                    # near adjacency
                    dist = float(np.linalg.norm(np.maximum(0, np.maximum(amin-bmax, bmin-amax))))
                    if dist <= gap*2:
                        rel, conf, ev = "ADJACENT_TO", 0.35, {"bbox_distance": round(dist,4)}
                    elif _center_aligned(amin, amax, bmin, bmax, tol=0.05*diag):
                        rel, conf, ev = "ALIGNED_WITH", 0.3, {"center_aligned": True}
            if rel:
                G.add_edge(a["component_id"], b["component_id"], relationship=rel, confidence=conf)
                edges.append({"source": a["component_id"], "target": b["component_id"],
                              "relationship": rel, "evidence": ev, "confidence": conf})
    return {"nodes": [c["component_id"] for c in components], "edges": edges}


def _horizontal_overlap(amin, amax, bmin, bmax, up_axis) -> float:
    dims = [k for k in range(3) if k != up_axis]
    total = 0.0
    for k in dims:
        total += _overlap_1d(amin[k], amax[k], bmin[k], bmax[k])
    return total


def _center_aligned(amin, amax, bmin, bmax, tol) -> bool:
    ca = (amin+amax)/2; cb = (bmin+bmax)/2
    dims = [k for k in range(3)]
    hits = sum(1 for k in dims if abs(ca[k]-cb[k]) <= tol)
    return hits >= 2
