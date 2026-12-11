"""Preview + thumbnail generation.

Produces a web-loadable GLB preview (separate from the untouched source) and a
real geometric thumbnail rendered by projecting the mesh onto its principal
plane with PIL. We do NOT fake thumbnails with stock images.
"""
from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageDraw

import trimesh

THUMB_SIZE = 512


def _load_scene(source_path: str) -> trimesh.Scene:
    loaded = trimesh.load(source_path, force="scene")
    if isinstance(loaded, trimesh.Trimesh):
        loaded = trimesh.Scene(loaded)
    return loaded


def export_preview_glb(source_path: str, out_path: str) -> int:
    """Export the (possibly converted) model to GLB for browser preview."""
    scene = _load_scene(source_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    scene.export(out_path)
    tri = 0
    for m in scene.geometry.values():
        if isinstance(m, trimesh.Trimesh):
            tri += len(m.faces)
    return tri


def render_thumbnail(source_path: str, out_path: str, size: int = THUMB_SIZE) -> bool:
    """Render a genuine wireframe/silhouette thumbnail via PCA projection."""
    try:
        scene = _load_scene(source_path)
    except Exception:
        return False
    verts_all = []
    edges = []
    offset = 0
    for m in scene.geometry.values():
        if not isinstance(m, trimesh.Trimesh) or len(m.vertices) == 0:
            continue
        v = np.asarray(m.vertices, float)
        verts_all.append(v)
        e = np.asarray(m.edges_unique, int) + offset
        if len(e) > 4000:
            e = e[np.random.default_rng(0).choice(len(e), 4000, replace=False)]
        edges.append(e)
        offset += len(v)
    if not verts_all:
        return False
    verts = np.vstack(verts_all)
    edges = np.vstack(edges) if edges else np.zeros((0, 2), int)

    # project onto the two most significant PCA axes
    center = verts.mean(axis=0)
    c = verts - center
    cov = np.cov(c.T)
    _, evecs = np.linalg.eigh(cov)
    order = np.argsort(np.linalg.eigh(cov)[0])[::-1]
    basis = evecs[:, order][:, :2]
    proj = c @ basis
    mn = proj.min(axis=0); mx = proj.max(axis=0)
    span = np.where((mx - mn) == 0, 1.0, mx - mn)
    pad = 0.08 * size
    xy = (proj - mn) / span * (size - 2 * pad) + pad
    xy[:, 1] = size - xy[:, 1]  # flip Y for image coords

    img = Image.new("RGB", (size, size), (24, 26, 32))
    draw = ImageDraw.Draw(img)
    if len(edges):
        for a, b in edges:
            draw.line([tuple(xy[a]), tuple(xy[b])], fill=(120, 170, 230), width=1)
    # bbox frame accent
    draw.rectangle([pad/2, pad/2, size - pad/2, size - pad/2], outline=(60, 70, 90))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, format="PNG")
    return True
