"""Reconstruction Intelligence.

Builds the Reconstruction Profile stored with every asset — the structured
data a future re-modelling / low-poly / modular-composition agent will need.
It does NOT reconstruct anything; it records geometry, shape, component,
spatial and hint information, each inference tagged with confidence/evidence.
"""
from __future__ import annotations

ENGINE_VERSION = "1.0.0"
ALGO = "reconstruction-heuristics@analysis-engine-1.0.0"


def _main_shape(shape_features: dict) -> tuple[str, float, str]:
    cands = (shape_features or {}).get("primitive_candidates") or []
    if cands:
        best = max(cands, key=lambda c: c.get("confidence", 0))
        if best.get("confidence", 0) >= 0.85:
            return best["primitive"], float(best["confidence"]), best.get("algorithm", "")
    return "complex_mesh", 0.5, "no_dominant_primitive"


def build_profile(
    *,
    geometry_metrics: dict,
    shape_features: dict,
    components: list[dict],
    materials: list[dict],
    spatial_graph: dict,
    classification: dict,
) -> dict:
    tri = geometry_metrics.get("triangle_count", 0)
    dims = geometry_metrics.get("dimensions")
    bbox = geometry_metrics.get("bounding_box")

    main_shape, shape_conf, shape_algo = _main_shape(shape_features)

    original_geometry = {
        "original_dimensions": dims,
        "original_bounding_box": bbox,
        "original_transform": "identity (world space normalised)",  # TODO: record node transforms per-component
        "original_triangle_count": tri,
        "original_vertex_count": geometry_metrics.get("vertex_count"),
        "mesh_structure": {
            "mesh_count": geometry_metrics.get("mesh_count"),
            "object_count": geometry_metrics.get("object_count"),
            "component_count": len(components),
        },
    }

    shape_representation = {
        "main_shape": main_shape,
        "main_shape_confidence": round(shape_conf, 3),
        "main_shape_algorithm": shape_algo,
        "primitive_candidates": (shape_features or {}).get("primitive_candidates") or [],
        "aspect_ratio": (shape_features or {}).get("aspect_ratio"),
        "symmetry": (shape_features or {}).get("symmetry"),
        "curvature": (shape_features or {}).get("curvature"),
        "silhouette_features": "derived from bounding box + PCA (V1)",
    }

    component_representation = {
        "components": [
            {
                "component_id": c["component_id"],
                "semantic_role": c.get("semantic_role"),
                "role_confidence": c.get("confidence"),
                "bounding_box": c.get("bounding_box"),
                "position": c.get("position"),
                "rotation": c.get("rotation"),
                "scale": c.get("scale"),
                "dimensions": c.get("dimensions"),
                "triangle_count": c.get("triangle_count"),
            }
            for c in components
        ],
        "hierarchy": {c["component_id"]: c.get("parent_id") for c in components},
        "material_assignments": {c["component_id"]: c.get("material_ids") for c in components},
    }

    # hints
    tri_budget = int(tri * 0.3) if tri else None
    high_tri = [c["component_id"] for c in components if c.get("triangle_count", 0) > max(500, tri * 0.3)]
    reusable = [c["component_id"] for c in components] if len(components) > 1 else []
    primitive_rebuild = [c.get("primitive") for c in (shape_features or {}).get("primitive_candidates", []) if c.get("confidence", 0) >= 0.85]

    hints = {
        "suggested_reconstruction_strategy": (
            f"primitive_rebuild:{main_shape}" if main_shape != "complex_mesh" else "component_rebuild_from_parts"
        ),
        "primitive_rebuild_candidates": primitive_rebuild,
        "parts_suitable_for_reuse": reusable,
        "parts_suitable_for_simplification": high_tri,
        "parts_suitable_for_removal": [],
        "parts_requiring_custom_modeling": [c["component_id"] for c in components if c.get("semantic_role") == "UNKNOWN"],
        "suggested_low_poly_budget": tri_budget,
        "suggested_lod_levels": [1.0, 0.5, 0.25],
        "classification_confidence": classification.get("confidence"),
    }

    validation_reference = {
        "original_dimensions": dims,
        "original_component_positions": {c["component_id"]: c.get("position") for c in components},
        "original_triangle_count": tri,
        "original_material_count": len(materials),
    }

    return {
        "original_geometry": original_geometry,
        "shape_representation": shape_representation,
        "component_representation": component_representation,
        "spatial_graph": spatial_graph,
        "reconstruction_hints": hints,
        "validation_reference": validation_reference,
        "provenance": {"algorithm": ALGO, "engine_version": ENGINE_VERSION,
                        "note": "Inferences are heuristic; geometry parameters alone cannot losslessly restore a model."},
    }
