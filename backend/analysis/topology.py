"""Topology analysis for a single triangle mesh.

Distinguishes:
  * connected components / mesh islands (geometrically disconnected shells)
  * boundary edges (open boundaries)
  * non-manifold edges (shared by >2 faces)
  * Euler characteristic & genus-based hole estimate
  * winding / normal consistency
"""
from __future__ import annotations

import numpy as np
import trimesh

ALGO = "trimesh@analysis-engine-1.0.0"


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def connected_component_count(mesh: trimesh.Trimesh, max_triangles: int = 2_000_000) -> int | None:
    if len(mesh.faces) > max_triangles:
        return None  # avoid pathological split cost on huge meshes
    def _inner():
        parts = mesh.split(only_watertight=False)
        return int(len(parts))
    return _safe(_inner)


def analyze(mesh: trimesh.Trimesh) -> dict:
    def _edges():
        e = mesh.edges_sorted
        if len(e) == 0:
            return 0, 0
        uniq, counts = np.unique(e, axis=0, return_counts=True)
        return int((counts == 1).sum()), int((counts > 2).sum())

    boundary, non_manifold = _safe(_edges, (None, None))
    euler = _safe(lambda: int(mesh.euler_number))
    # genus/holes estimate only meaningful for closed orientable surfaces
    holes = None
    if euler is not None and mesh.is_watertight:
        try:
            genus = max(0, (2 - euler) / 2.0)
            holes = int(round(genus))
        except Exception:
            holes = None

    normal_consistency = _safe(
        lambda: 1.0 if mesh.is_winding_consistent else 0.0
    )

    return {
        "connected_components": connected_component_count(mesh),
        "mesh_islands": connected_component_count(mesh),
        "boundary_edges": boundary,
        "non_manifold_edges": non_manifold,
        "euler_number": euler,
        "holes": holes,
        "normal_consistency": normal_consistency,
    }


def aggregate(per_mesh: list[dict]) -> dict:
    if not per_mesh:
        return {"connected_components": 0, "mesh_islands": 0}
    comps = [m["connected_components"] for m in per_mesh if m.get("connected_components") is not None]
    return {
        "connected_components": int(sum(comps)) if comps else None,
        "mesh_islands": int(sum(comps)) if comps else None,
        "boundary_edges": sum((m.get("boundary_edges") or 0) for m in per_mesh),
        "non_manifold_edges": sum((m.get("non_manifold_edges") or 0) for m in per_mesh),
        "holes": sum((m.get("holes") or 0) for m in per_mesh),
        "normal_consistency": (
            float(np.mean([m["normal_consistency"] for m in per_mesh if m.get("normal_consistency") is not None]))
            if any(m.get("normal_consistency") is not None for m in per_mesh)
            else None
        ),
    }
