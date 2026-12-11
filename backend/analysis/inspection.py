"""Model Inspection Pipeline — the single entry point for analysing a model.

Every asset must pass through :func:`inspect_model` before entering the
library. It orchestrates: load -> geometry -> topology -> components ->
materials -> spatial graph -> connectors -> classification -> reconstruction.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from backend.analysis import (
    classification as classification_mod,
    components as components_mod,
    connectors as connectors_mod,
    geometry as geometry_mod,
    materials as materials_mod,
    reconstruction as reconstruction_mod,
    spatial as spatial_mod,
    topology as topology_mod,
)
from backend.analysis.model_io import LoadedModel, load_model

ENGINE_VERSION = "1.0.0"
ALGORITHM_VERSIONS = {
    "geometry": geometry_mod.ALGO,
    "topology": topology_mod.ALGO,
    "components": components_mod.ALGO,
    "materials": materials_mod.ALGO,
    "spatial": spatial_mod.ALGO,
    "connectors": connectors_mod.ALGO,
    "classification": classification_mod.RuleBasedClassifier.name,
    "reconstruction": reconstruction_mod.ALGO,
}

DEFAULT_UNIT = "metre"
DEFAULT_COORD = "right-handed, Y-up (glTF convention)"
DEFAULT_UP_AXIS = 1  # Y


@dataclass
class InspectionResult:
    source_format: str
    unit: str
    coordinate_system: str
    geometry_metrics: dict
    shape_features: dict
    topology: dict
    components: list[dict]
    materials: list[dict]
    spatial_graph: dict
    connectors: list[dict]
    semantic_classification: dict
    reconstruction_profile: dict
    warnings: list[str] = field(default_factory=list)
    engine_version: str = ENGINE_VERSION
    algorithm_versions: dict = field(default_factory=lambda: dict(ALGORITHM_VERSIONS))


def _world_bounds(mesh, transform) -> np.ndarray:
    verts = np.asarray(mesh.vertices, float)
    if len(verts) == 0:
        return np.zeros((2, 3))
    if len(verts) > 200_000:
        verts = verts[np.random.default_rng(0).choice(len(verts), 200_000, replace=False)]
    R = transform[:3, :3]; t = transform[:3, 3]
    world = verts @ R.T + t
    return np.array([world.min(axis=0), world.max(axis=0)])


def inspect_model(path: str, *, up_axis: int = DEFAULT_UP_AXIS,
                  classifier: str | None = None, source_tags: list[str] | None = None,
                  name: str | None = None) -> InspectionResult:
    model: LoadedModel = load_model(path)
    geoms = model.geometries

    per_mesh_metrics: list[dict] = []
    per_mesh_topo: list[dict] = []
    world_boxes: list[np.ndarray] = []
    for gname, mesh in geoms.items():
        per_mesh_metrics.append(geometry_mod.mesh_metrics(mesh))
        per_mesh_topo.append(topology_mod.analyze(mesh))
        world_boxes.append(_world_bounds(mesh, model.node_transform(gname)))

    scene_min = np.min([b[0] for b in world_boxes], axis=0)
    scene_max = np.max([b[1] for b in world_boxes], axis=0)
    geometry_metrics = geometry_mod.aggregate(per_mesh_metrics, np.array([scene_min, scene_max]))
    topology = topology_mod.aggregate(per_mesh_topo)

    components = components_mod.analyze_components(model, up_axis=up_axis)
    materials = materials_mod.analyze_materials(model)
    spatial_graph = spatial_mod.analyze_spatial(components, up_axis=up_axis)
    connectors = connectors_mod.analyze_connectors(components, up_axis=up_axis)

    cls = classification_mod.get_classifier(classifier)
    cls_result = cls.classify({
        "name": name or path.split("/")[-1],
        "source_tags": source_tags or [],
        "object_names": [c.get("object_name") for c in components],
        "geometry_metrics": geometry_metrics,
        "shape_features": geometry_metrics.get("shape_features"),
        "components": components,
        "materials": materials,
        "spatial_graph": spatial_graph,
    })
    semantic_classification = cls_result.to_dict()

    reconstruction_profile = reconstruction_mod.build_profile(
        geometry_metrics=geometry_metrics,
        shape_features=geometry_metrics.get("shape_features") or {},
        components=components,
        materials=materials,
        spatial_graph=spatial_graph,
        classification=semantic_classification,
    )

    return InspectionResult(
        source_format=model.source_format,
        unit=DEFAULT_UNIT,
        coordinate_system=DEFAULT_COORD,
        geometry_metrics=geometry_metrics,
        shape_features=geometry_metrics.get("shape_features") or {},
        topology=topology,
        components=components,
        materials=materials,
        spatial_graph=spatial_graph,
        connectors=connectors,
        semantic_classification=semantic_classification,
        reconstruction_profile=reconstruction_profile,
        warnings=list(model.warnings),
    )
