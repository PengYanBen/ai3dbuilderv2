"""Geometry metric tests on known shapes."""
import numpy as np
import trimesh

from backend.analysis import geometry


def test_cube_metrics():
    cube = trimesh.creation.box(extents=(2, 2, 2))
    m = geometry.mesh_metrics(cube)
    assert m["vertex_count"] == 8
    assert m["triangle_count"] == 12
    assert m["watertight"] is True
    assert m["manifold"] is True
    assert abs(m["volume"] - 8.0) < 1e-6
    assert abs(m["surface_area"] - 24.0) < 1e-6
    assert m["bounding_box"]["min"] == [-1.0, -1.0, -1.0]
    assert m["bounding_box"]["max"] == [1.0, 1.0, 1.0]


def test_box_primitive_candidate_detected():
    cube = trimesh.creation.box(extents=(2, 2, 2))
    m = geometry.mesh_metrics(cube)
    prims = [c["primitive"] for c in m["shape_features"]["primitive_candidates"]]
    assert "box" in prims


def test_pca_axes_orthonormal():
    cube = trimesh.creation.box(extents=(4, 2, 1))
    m = geometry.mesh_metrics(cube)
    axes = np.array(m["shape_features"]["pca_axes"])
    assert axes.shape == (3, 3)
    # rows roughly orthonormal
    gram = axes @ axes.T
    assert np.allclose(gram, np.eye(3), atol=1e-6)


def test_aggregate_scene():
    a = trimesh.creation.box(extents=(1, 1, 1))
    b = trimesh.creation.box(extents=(1, 1, 1))
    b.apply_translation([3, 0, 0])
    ma = geometry.mesh_metrics(a)
    mb = geometry.mesh_metrics(b)
    bounds = np.array([[-0.5, -0.5, -0.5], [3.5, 0.5, 0.5]])
    agg = geometry.aggregate([ma, mb], bounds)
    assert agg["mesh_count"] == 2
    assert agg["triangle_count"] == 24
    assert abs(agg["dimensions"][0] - 4.0) < 1e-6


def test_open_mesh_not_watertight(tmp_path):
    box = trimesh.creation.box(extents=(2, 2, 2))
    box.update_faces(np.arange(len(box.faces) - 2))
    m = geometry.mesh_metrics(box)
    assert m["watertight"] is False
    assert (m["open_boundaries"] or 0) > 0
