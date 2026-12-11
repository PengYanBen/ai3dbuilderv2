"""Geometry metrics + shape features computed from a single triangle mesh.

All functions are defensive: a metric that cannot be computed for a given
mesh returns ``None`` (and is reported as such) rather than fabricating a
value. Units are assumed to be metres (see inspection; the source unit is
recorded separately).
"""
from __future__ import annotations

import numpy as np
import trimesh

ALGO = "trimesh+scipy/numpy@analysis-engine-1.0.0"


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _non_manifold_and_boundary(mesh: trimesh.Trimesh) -> tuple[int | None, int | None]:
    def _inner():
        edges = mesh.edges_sorted  # (n, 2) sorted vertex index pairs per face edge
        if len(edges) == 0:
            return 0, 0
        uniq, counts = np.unique(edges, axis=0, return_counts=True)
        non_manifold = int((counts > 2).sum())
        boundary = int((counts == 1).sum())
        return non_manifold, boundary

    res = _safe(_inner, (None, None))
    return res


def _degenerate_faces(mesh: trimesh.Trimesh) -> int | None:
    def _inner():
        if len(mesh.faces) == 0:
            return 0
        return int((mesh.area_faces < 1e-12).sum())

    return _safe(_inner)


def pca_axes(vertices: np.ndarray) -> tuple[list[list[float]] | None, list[float] | None]:
    def _inner():
        if len(vertices) < 4:
            return None, None
        centered = vertices - vertices.mean(axis=0)
        cov = np.cov(centered.T)
        evals, evecs = np.linalg.eigh(cov)
        order = np.argsort(evals)[::-1]
        evecs = evecs[:, order]
        evals = evals[order]
        return evecs.T.tolist(), [float(x) for x in evals]

    return _safe(_inner, (None, None))


def obb(mesh: trimesh.Trimesh) -> dict | None:
    def _inner():
        box = mesh.bounding_box_oriented
        return {
            "extents": [float(x) for x in box.extents],
            "transform": np.asarray(box.transform).tolist(),
            "volume": float(box.volume),
        }

    return _safe(_inner)


def convexity(mesh: trimesh.Trimesh) -> tuple[float | None, dict | None]:
    def _inner():
        hull = mesh.convex_hull
        hv = float(hull.volume)
        mv = float(mesh.volume) if mesh.is_watertight else None
        conf = None
        if mv and hv > 0:
            conf = float(min(1.0, max(0.0, mv / hv)))
        return conf, {"hull_volume": hv, "hull_area": float(hull.area), "vertices": int(len(hull.vertices))}

    return _safe(_inner, (None, None))


def sharp_edges(mesh: trimesh.Trimesh, threshold_deg: float = 45.0) -> int | None:
    def _inner():
        angles = mesh.face_adjacency_angles
        if angles is None or len(angles) == 0:
            return 0
        return int((np.degrees(angles) > threshold_deg).sum())

    return _safe(_inner)


def curvature_stats(mesh: trimesh.Trimesh) -> dict | None:
    """Approximate mean curvature via dihedral-angle-weighted vertex variation.

    Full discrete curvature needs a radius parameter and can be slow on large
    meshes; we report a lightweight, clearly-labelled proxy.
    """
    def _inner():
        angles = mesh.face_adjacency_angles
        if angles is None or len(angles) == 0:
            return None
        deg = np.degrees(angles)
        return {
            "method": "dihedral_angle_proxy",
            "mean_deg": float(np.mean(deg)),
            "std_deg": float(np.std(deg)),
            "p95_deg": float(np.percentile(deg, 95)),
        }

    return _safe(_inner)


def symmetry(mesh: trimesh.Trimesh, max_samples: int = 2000) -> dict | None:
    """Coarse reflection-symmetry estimate about principal planes through centroid."""
    def _inner():
        verts = mesh.vertices
        if len(verts) < 20:
            return None
        idx = np.arange(len(verts))
        if len(idx) > max_samples:
            idx = np.random.default_rng(42).choice(idx, max_samples, replace=False)
        sample = verts[idx]
        centroid = verts.mean(axis=0)
        diag = float(np.linalg.norm(mesh.extents)) or 1.0
        tol = 0.02 * diag
        from scipy.spatial import cKDTree

        tree = cKDTree(sample)
        best = {"axis": None, "score": 0.0}
        for axis in range(3):
            refl = sample.copy()
            refl[:, axis] = 2 * centroid[axis] - refl[:, axis]
            dist, _ = tree.query(refl)
            score = float((dist < tol).mean())
            if score > best["score"]:
                best = {"axis": "xyz"[axis], "score": score}
        return {"best_axis": best["axis"], "score": round(best["score"], 3), "tol": tol}

    return _safe(_inner)


def fit_primitives(mesh: trimesh.Trimesh) -> list[dict]:
    """Heuristic primitive fitting. Every candidate carries confidence + error."""
    out: list[dict] = []
    if len(mesh.faces) == 0:
        return out
    extents = np.asarray(mesh.extents, dtype=float)
    order = np.sort(extents)
    max_ext = float(order[-1]) or 1.0

    # Plane: extremely thin along one axis.
    if order[0] <= 0.02 * max_ext:
        out.append({
            "primitive": "plane",
            "confidence": 0.6,
            "error": float(order[0]),  # thickness
            "algorithm": "bbox_thin_axis",
            "params": {"normal_axis": int(np.argmin(extents))},
        })

    vol = _safe(lambda: float(mesh.volume) if mesh.is_watertight else None)
    box = _safe(lambda: mesh.bounding_box_oriented)
    if vol and vol > 0 and box is not None:
        box_vol = float(box.volume)
        if box_vol > 0:
            ratio = vol / box_vol
            if ratio >= 0.90:
                out.append({
                    "primitive": "box",
                    "confidence": round(min(1.0, ratio), 3),
                    "error": round(abs(1 - ratio), 4),
                    "algorithm": "obb_volume_ratio",
                    "params": {"extents": [float(x) for x in box.extents]},
                })
        # Sphere: compare to bounding sphere of centroid.
        try:
            center = mesh.centroid
            r = float(np.max(np.linalg.norm(mesh.vertices - center, axis=1)))
            sphere_vol = 4.0 / 3.0 * np.pi * r ** 3
            if sphere_vol > 0:
                sratio = vol / sphere_vol
                if sratio >= 0.90:
                    out.append({
                        "primitive": "sphere",
                        "confidence": round(min(1.0, sratio), 3),
                        "error": round(abs(1 - sratio), 4),
                        "algorithm": "bounding_sphere_volume_ratio",
                        "params": {"radius": r},
                    })
            # Cylinder along principal axis.
            axis = int(np.argmax(extents))
            height = float(extents[axis])
            other = [float(extents[i]) for i in range(3) if i != axis]
            radius = float(min(other) / 2.0)
            cyl_vol = np.pi * radius ** 2 * height
            if cyl_vol > 0:
                cratio = vol / cyl_vol
                if cratio >= 0.90 and abs(other[0] - other[1]) <= 0.1 * max(other[0], other[1]):
                    out.append({
                        "primitive": "cylinder",
                        "confidence": round(min(1.0, cratio), 3),
                        "error": round(abs(1 - cratio), 4),
                        "algorithm": "bbox_cylinder_volume_ratio",
                        "params": {"axis": axis, "radius": radius, "height": height},
                    })
        except Exception:
            pass
    return out


def mesh_metrics(mesh: trimesh.Trimesh) -> dict:
    """Full metric set for a single Trimesh."""
    non_manifold, boundary = _non_manifold_and_boundary(mesh)
    pca, eigvals = pca_axes(mesh.vertices)
    obb_d = obb(mesh)
    conv, hull = convexity(mesh)
    dims = [float(x) for x in mesh.extents]
    sorted_dims = sorted([d for d in dims if d > 0], reverse=True)
    aspect = None
    if len(sorted_dims) >= 2 and sorted_dims[-1] > 0:
        aspect = [round(sorted_dims[0] / sorted_dims[-1], 4)] if sorted_dims[-1] else None

    watertight = bool(mesh.is_watertight)
    manifold = None
    if non_manifold is not None and boundary is not None:
        manifold = bool(non_manifold == 0) and bool(boundary == 0) and watertight

    return {
        "vertex_count": int(len(mesh.vertices)),
        "edge_count": int(len(mesh.edges_unique)) if hasattr(mesh, "edges_unique") else None,
        "face_count": int(len(mesh.faces)),
        "triangle_count": int(len(mesh.faces)),
        "bounding_box": {
            "min": [float(x) for x in mesh.bounds[0]],
            "max": [float(x) for x in mesh.bounds[1]],
        },
        "dimensions": dims,
        "center_of_mass": _safe(lambda: [float(x) for x in mesh.center_mass]),
        "volume": _safe(lambda: float(mesh.volume) if mesh.is_watertight else None),
        "surface_area": _safe(lambda: float(mesh.area)),
        "watertight": watertight,
        "manifold": manifold,
        "degenerate_faces": _degenerate_faces(mesh),
        "non_manifold_edges": non_manifold,
        "open_boundaries": boundary,
        # shape features
        "shape_features": {
            "pca_axes": pca,
            "pca_eigenvalues": eigvals,
            "obb": obb_d,
            "aspect_ratio": aspect,
            "convex_hull": hull,
            "convexity": conv,
            "symmetry": symmetry(mesh),
            "curvature": curvature_stats(mesh),
            "sharp_edges": sharp_edges(mesh),
            "primitive_candidates": fit_primitives(mesh),
        },
    }


def aggregate(per_mesh: list[dict], scene_bounds: np.ndarray) -> dict:
    """Aggregate per-geometry metrics into scene-level geometry_metrics."""
    if not per_mesh:
        raise ValueError("no meshes to aggregate")
    total_vertices = sum(m["vertex_count"] for m in per_mesh)
    total_faces = sum(m["face_count"] for m in per_mesh)
    total_edges = sum((m.get("edge_count") or 0) for m in per_mesh)
    volumes = [m["volume"] for m in per_mesh if m.get("volume") is not None]
    areas = [m["surface_area"] for m in per_mesh if m.get("surface_area") is not None]
    non_manifold = sum((m.get("non_manifold_edges") or 0) for m in per_mesh)
    boundary = sum((m.get("open_boundaries") or 0) for m in per_mesh)
    degenerate = sum((m.get("degenerate_faces") or 0) for m in per_mesh)
    dims = [float(x) for x in (scene_bounds[1] - scene_bounds[0])]

    # aggregate shape features at scene level from the largest mesh
    largest = max(per_mesh, key=lambda m: m["triangle_count"])
    return {
        "vertex_count": total_vertices,
        "edge_count": total_edges or None,
        "face_count": total_faces,
        "triangle_count": total_faces,
        "mesh_count": len(per_mesh),
        "object_count": len(per_mesh),
        "bounding_box": {
            "min": [float(x) for x in scene_bounds[0]],
            "max": [float(x) for x in scene_bounds[1]],
        },
        "dimensions": dims,
        "center_of_mass": None,
        "volume": float(sum(volumes)) if volumes else None,
        "surface_area": float(sum(areas)) if areas else None,
        "watertight": all(bool(m.get("watertight")) for m in per_mesh),
        "manifold": (non_manifold == 0 and boundary == 0) if per_mesh else None,
        "degenerate_faces": degenerate,
        "non_manifold_edges": non_manifold,
        "open_boundaries": boundary,
        "shape_features": largest["shape_features"],
    }
