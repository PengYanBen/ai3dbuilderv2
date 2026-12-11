"""Material & UV analysis.

Extracts PBR / simple material attributes and UV presence from trimesh
visuals. Missing attributes are reported as ``None`` rather than guessed.
"""
from __future__ import annotations

import numpy as np
import trimesh

from backend.analysis.model_io import LoadedModel

ALGO = "trimesh-visual@analysis-engine-1.0.0"


def _rgba(x):
    try:
        arr = np.asarray(x, dtype=float).ravel().tolist()
        return arr
    except Exception:
        return None


def _extract_from_visual(mesh: trimesh.Trimesh) -> dict:
    visual = getattr(mesh, "visual", None)
    out = {
        "name": None, "base_color": None, "metallic": None, "roughness": None,
        "alpha_mode": None, "normal_map": None, "texture_maps": None,
        "uv_layers": [], "uv_islands": None,
    }
    if visual is None:
        return out
    material = getattr(visual, "material", None)
    if material is not None:
        out["name"] = getattr(material, "name", None)
        for attr in ("baseColorFactor", "main_color"):
            if hasattr(material, attr):
                out["base_color"] = _rgba(getattr(material, attr))
                break
        out["metallic"] = getattr(material, "metallicFactor", None)
        out["roughness"] = getattr(material, "roughnessFactor", None)
        out["alpha_mode"] = getattr(material, "alphaMode", None)
        maps = {}
        for m_name in ("baseColorTexture", "metallicRoughnessTexture", "normalTexture",
                       "emissiveTexture", "occlusionTexture", "image"):
            val = getattr(material, m_name, None)
            if val is not None:
                maps[m_name] = type(val).__name__
        out["texture_maps"] = maps or None
        nm = getattr(material, "normalTexture", None)
        out["normal_map"] = "normalTexture" if nm is not None else None
    # UV
    uv = getattr(visual, "uv", None)
    if uv is not None and len(np.asarray(uv)) > 0:
        out["uv_layers"] = ["uv0"]
        out["uv_islands"] = _count_uv_islands(np.asarray(uv))
    return out


def _count_uv_islands(uv: np.ndarray) -> int | None:
    """Very small UV-island estimate by clustering UV points into a grid."""
    try:
        if len(uv) < 3:
            return None
        cells = np.floor((uv - uv.min(axis=0)) / (np.ptp(uv, axis=0) + 1e-9) * 16)
        uniq = np.unique(cells, axis=0)
        return int(min(len(uniq), 4096))
    except Exception:
        return None


def analyze_materials(model: LoadedModel) -> list[dict]:
    geoms = model.geometries
    seen: dict[str, int] = {}
    materials: list[dict] = []
    for name, mesh in geoms.items():
        info = _extract_from_visual(mesh)
        key = info["name"] or f"material-of-{name}"
        if key in seen:
            # same material reused; annotate usage
            continue
        info["material_index"] = len(materials)
        info["used_by_geometry"] = name
        seen[key] = info["material_index"]
        materials.append(info)
    if not materials:
        materials.append({
            "material_index": 0, "name": "default", "base_color": None,
            "metallic": None, "roughness": None, "alpha_mode": None,
            "normal_map": None, "texture_maps": None, "uv_layers": [], "uv_islands": None,
        })
    return materials
