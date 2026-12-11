"""Topology, component and spatial-graph tests."""
import os

import trimesh

from backend.analysis import components, spatial, topology
from backend.analysis.inspection import inspect_model


def test_cube_topology():
    cube = trimesh.creation.box(extents=(2, 2, 2))
    t = topology.analyze(cube)
    assert t["connected_components"] == 1
    assert t["boundary_edges"] == 0
    assert t["non_manifold_edges"] == 0
    assert t["normal_consistency"] == 1.0


def test_multi_island_detected(models_dir):
    r = inspect_model(os.path.join(models_dir, "multi_island.obj"))
    assert r.topology["connected_components"] == 2


def test_open_mesh_has_boundary(models_dir):
    r = inspect_model(os.path.join(models_dir, "open_mesh.stl"))
    assert (r.topology["boundary_edges"] or 0) > 0
    assert r.geometry_metrics["watertight"] is False


def test_building_components_and_roles(models_dir):
    r = inspect_model(os.path.join(models_dir, "building_multi.glb"))
    assert len(r.components) == 6
    roles = {c["semantic_role"] for c in r.components}
    assert "Wall" in roles and "Roof" in roles and "Floor" in roles
    # every component has a confidence and bbox
    for c in r.components:
        assert 0.0 <= c["confidence"] <= 1.0
        assert c["bounding_box"]["min"] and c["bounding_box"]["max"]


def test_spatial_graph_built(models_dir):
    r = inspect_model(os.path.join(models_dir, "building_multi.glb"))
    edges = r.spatial_graph["edges"]
    assert len(edges) > 0
    valid_rels = set(spatial.RELATIONS)
    for e in edges:
        assert e["relationship"] in valid_rels
        assert 0.0 <= e["confidence"] <= 1.0


def test_component_metrics_positive(models_dir):
    r = inspect_model(os.path.join(models_dir, "building_multi.glb"))
    total_tri = sum(c["triangle_count"] for c in r.components)
    assert total_tri == r.geometry_metrics["triangle_count"]
