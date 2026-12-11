"""Manifest builder + JSON-Schema validation.

The manifest is the versioned, portable description of an asset consumed by
future agents / MCP servers / procedural modelling. It is generated from the
same analysis result that feeds the DB, so the two stay consistent.
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from jsonschema import Draft202012Validator

from backend.analysis.inspection import InspectionResult
from backend.config import BASE_DIR

SCHEMA_PATH = BASE_DIR / "schemas" / "asset_manifest_v1.json"
SCHEMA_VERSION = "1.0.0"


@lru_cache
def load_schema() -> dict:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_manifest(manifest: dict) -> list[str]:
    """Return a list of validation error strings (empty == valid)."""
    validator = Draft202012Validator(load_schema())
    return [f"{'/'.join(map(str, e.path))}: {e.message}" for e in validator.iter_errors(manifest)]


def build_manifest(
    *,
    asset: dict,
    inspection: InspectionResult,
    license: dict,
    files: list[dict],
    preview: dict,
    source_meta: dict | None = None,
    processing_status: str = "analyzed",
    stage_errors: list[str] | None = None,
    generated_at: str,
) -> dict:
    src = source_meta or {}
    manifest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "asset_id": asset["id"],
        "source": {
            "provider": asset.get("source_provider"),
            "external_id": asset.get("source_external_id"),
            "source_url": asset.get("source_url"),
            "author": asset.get("author"),
            "download_url": src.get("download_url"),
            "retrieved_at": src.get("retrieved_at"),
        },
        "license": {
            "license_name": license["license_name"],
            "spdx_id": license.get("spdx_id"),
            "license_url": license.get("license_url"),
            "group": license["group"],
            "commercial_use": license.get("commercial_use"),
            "non_commercial_restriction": bool(license.get("non_commercial_restriction", False)),
            "attribution_required": bool(license.get("attribution_required", False)),
            "modification_allowed": license.get("modification_allowed"),
            "redistribution_allowed": license.get("redistribution_allowed"),
            "share_alike_required": bool(license.get("share_alike_required", False)),
            "download_permission": license.get("download_permission", "unknown"),
            "evidence": license.get("license_evidence"),
            "verification_status": license.get("verification_status", "unknown"),
            "verification_timestamp": license.get("verification_timestamp"),
        },
        "metadata": {
            "name": asset["name"],
            "original_filename": asset.get("original_filename"),
            "file_format": asset["file_format"],
            "unit": inspection.unit,
            "coordinate_system": inspection.coordinate_system,
            "category": asset.get("category"),
            "sub_category": asset.get("sub_category"),
            "tags": asset.get("tags", []),
            "import_time": asset.get("created_at"),
        },
        "file_info": {
            "sha256": asset.get("file_hash_sha256"),
            "size_bytes": asset.get("file_size", 0),
            "file_format": asset["file_format"],
            "version": 1,
            "files": files,
        },
        "geometry_metrics": inspection.geometry_metrics,
        "shape_features": inspection.shape_features,
        "topology": inspection.topology,
        "components": inspection.components,
        "materials": inspection.materials,
        "spatial_graph": inspection.spatial_graph,
        "connectors": inspection.connectors,
        "semantic_classification": inspection.semantic_classification,
        "reconstruction_profile": inspection.reconstruction_profile,
        "preview": preview,
        "processing_status": {
            "status": processing_status,
            "errors": stage_errors or [],
        },
        "analysis_provenance": {
            "engine_version": inspection.engine_version,
            "generated_at": generated_at,
            "algorithms": inspection.algorithm_versions,
        },
    }
    return manifest
