"""Model loading / format handling.

Central entry point for turning a file on disk into a ``trimesh.Scene``.

Format support is honest about its limits:
  * Primary (must work): GLB, GLTF, OBJ, STL
  * Secondary: PLY, OFF, 3MF, DAE (loaded when trimesh supports it)
  * Needs external engine: BLEND (Blender), FBX (assimp), USD/USDZ (usd-core)
Anything we cannot genuinely parse raises :class:`UnsupportedFormat` with a
clear reason instead of pretending analysis succeeded.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
import trimesh

PRIMARY_FORMATS = {"glb", "gltf", "obj", "stl"}
SECONDARY_FORMATS = {"ply", "off", "3mf", "dae"}
NEEDS_ENGINE = {"blend": "Blender", "fbx": "Autodesk FBX / assimp", "usd": "usd-core", "usdz": "usd-core"}


class UnsupportedFormat(Exception):
    """Raised when a file format cannot be genuinely analyzed."""


@dataclass
class LoadedModel:
    scene: trimesh.Scene
    source_format: str
    warnings: list[str] = field(default_factory=list)

    @property
    def geometries(self) -> dict[str, trimesh.Trimesh]:
        return {k: v for k, v in self.scene.geometry.items() if isinstance(v, trimesh.Trimesh)}

    def node_transform(self, name: str) -> np.ndarray:
        try:
            transform, _ = self.scene.graph.get(name)
            return np.asarray(transform, dtype=float)
        except Exception:
            return np.eye(4)


def detect_format(path: str) -> str:
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    if ext == "gltf" and path.lower().endswith(".gltf"):
        return "gltf"
    return ext


def load_model(path: str) -> LoadedModel:
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    fmt = detect_format(path)
    if fmt in NEEDS_ENGINE:
        raise UnsupportedFormat(
            f"Format '.{fmt}' requires an external engine ({NEEDS_ENGINE[fmt]}) that is not available. "
            "Store the file but mark analysis as unsupported."
        )
    if fmt not in PRIMARY_FORMATS and fmt not in SECONDARY_FORMATS:
        raise UnsupportedFormat(f"Unrecognized model format '.{fmt}'.")

    warnings: list[str] = []
    try:
        loaded = trimesh.load(path, force="scene")
    except Exception as exc:  # noqa: BLE001
        # Some single-mesh formats return Trimesh without force support paths.
        try:
            mesh = trimesh.load(path)
        except Exception as exc2:
            raise UnsupportedFormat(f"Failed to parse '.{fmt}' file: {exc2}") from exc2
        if isinstance(mesh, trimesh.Trimesh):
            loaded = trimesh.Scene(mesh)
        else:
            raise UnsupportedFormat(f"Failed to parse '.{fmt}' file: {exc}") from exc

    if isinstance(loaded, trimesh.Trimesh):
        loaded = trimesh.Scene(loaded)
    if not isinstance(loaded, trimesh.Scene):
        raise UnsupportedFormat(f"Loaded object for '.{fmt}' is not a mesh/scene.")

    geoms = {k: v for k, v in loaded.geometry.items() if isinstance(v, trimesh.Trimesh)}
    if not geoms:
        raise UnsupportedFormat("File contained no triangle geometry.")
    empty = [k for k, m in geoms.items() if len(m.faces) == 0]
    if empty:
        warnings.append(f"{len(empty)} geometry node(s) had zero faces and were skipped.")
    return LoadedModel(scene=loaded, source_format=fmt, warnings=warnings)
