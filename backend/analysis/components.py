"""Component analysis.

A *component* is a movable/selectable part of the model. V1 treats each
geometry node in the scene as one component (the granularity most DCC tools
export), records its mesh-island count, world-space bounds and a heuristic
semantic role.

Semantic roles are RULE-BASED INFERENCE, never verified fact — every role
carries a confidence and the rule that produced it.
"""
from __future__ import annotations

import numpy as np
import trimesh

from backend.analysis import topology as topo
from backend.analysis.model_io import LoadedModel

ALGO = "rule-based@analysis-engine-1.0.0"

_NAME_RULES = [
    ("wall", "Wall"), ("roof", "Roof"), ("floor", "Floor"), ("ceiling", "Floor"),
    ("door", "Door"), ("window", "Window"), ("column", "Column"), ("pillar", "Column"),
    ("stair", "Stair"), ("step", "Stair"), ("beam", "Beam"), ("truss", "Beam"),
    ("frame", "Frame"), ("foundation", "Support"), ("support", "Support"),
    ("base", "Support"), ("decor", "Decoration"), ("ornament", "Decoration"),
    ("chimney", "Decoration"), ("tower", "MainStructure"), ("body", "MainStructure"),
    ("main", "MainStructure"), ("shell", "MainStructure"),
]


def _world_bounds(mesh: trimesh.Trimesh, transform: np.ndarray) -> np.ndarray:
    verts = np.asarray(mesh.vertices, dtype=float)
    if len(verts) == 0:
        return np.array([[0, 0, 0], [0, 0, 0]], dtype=float)
    # limit cost on very large meshes by subsampling for bounds estimate
    if len(verts) > 200_000:
        idx = np.random.default_rng(0).choice(len(verts), 200_000, replace=False)
        verts = verts[idx]
    R = transform[:3, :3]
    t = transform[:3, 3]
    world = verts @ R.T + t
    return np.array([world.min(axis=0), world.max(axis=0)])


def _decompose(transform: np.ndarray) -> tuple[list[float], list[float], list[float]]:
    R = transform[:3, :3]
    t = [float(x) for x in transform[:3, 3]]
    scale = [float(np.linalg.norm(R[:, i])) for i in range(3)]
    # rotation as euler (deg) for readability
    import math
    sy = math.sqrt(R[0, 0] ** 2 + R[1, 0] ** 2)
    if sy > 1e-6:
        rx = math.atan2(R[2, 1], R[2, 2])
        ry = math.atan2(-R[2, 0], sy)
        rz = math.atan2(R[1, 0], R[0, 0])
    else:
        rx = math.atan2(-R[1, 2], R[1, 1]); ry = math.atan2(-R[2, 0], sy); rz = 0.0
    rot = [math.degrees(rx), math.degrees(ry), math.degrees(rz)]
    return t, rot, scale


def _infer_role(name: str | None, dims: list[float], bounds: np.ndarray, is_single: bool) -> tuple[str, float, str]:
    lname = (name or "").lower()
    for kw, role in _NAME_RULES:
        if kw in lname:
            return role, 0.7, f"name_keyword:{kw}"
    # geometry heuristics
    dx, dy, dz = dims
    horiz = sorted([dx, dz])
    if dy <= 0.15 * max(dx, dz) and min(dx, dz) > 0:  # very flat horizontally
        return "Floor", 0.35, "geometry:flat_horizontal"
    if dz <= 0.15 * max(dx, dy) and len(horiz) == 2:  # thin one horizontal axis -> wall-like
        return "Wall", 0.3, "geometry:thin_vertical"
    if is_single:
        return "MainStructure", 0.4, "only_component"
    return "UNKNOWN", 0.0, "no_rule_matched"


def analyze_components(model: LoadedModel, *, up_axis: int = 1) -> list[dict]:
    geoms = model.geometries
    names = list(geoms.keys())
    components: list[dict] = []
    single = len(names) == 1
    for idx, name in enumerate(names):
        mesh = geoms[name]
        transform = model.node_transform(name)
        bounds = _world_bounds(mesh, transform)
        dims = [float(x) for x in (bounds[1] - bounds[0])]
        position, rotation, scale = _decompose(transform)
        t = topo.analyze(mesh)
        role, conf, evidence = _infer_role(name, dims, bounds, single)
        material_ids = []
        try:
            mat = getattr(mesh.visual, "material", None)
            if mat is not None:
                material_ids = [0]
        except Exception:
            pass
        components.append({
            "component_id": f"comp-{idx:03d}",
            "node_id": idx,
            "object_name": name,
            "mesh_name": name,
            "component_type": role if role != "UNKNOWN" else None,
            "semantic_role": role,
            "confidence": round(conf, 3),
            "role_evidence": evidence,
            "bounding_box": {"min": [float(x) for x in bounds[0]], "max": [float(x) for x in bounds[1]]},
            "position": position,
            "rotation": rotation,
            "scale": scale,
            "dimensions": dims,
            "vertex_count": int(len(mesh.vertices)),
            "triangle_count": int(len(mesh.faces)),
            "material_ids": material_ids,
            "connected_component_ids": [t["connected_components"]] if t.get("connected_components") is not None else [],
            "parent_id": None,
            "child_ids": [],
        })
    # hierarchy: try scene graph edges
    try:
        edges = model.scene.graph.to_edgelist()
        name_to_id = {n: c["component_id"] for n, c in zip(names, components)}
        for parent, child, _attr in edges:
            if child in name_to_id and parent in name_to_id and parent != child:
                cid = name_to_id[child]
                pid = name_to_id[parent]
                for c in components:
                    if c["component_id"] == cid:
                        c["parent_id"] = pid
                    if c["component_id"] == pid:
                        c["child_ids"].append(cid)
    except Exception:
        pass
    return components
