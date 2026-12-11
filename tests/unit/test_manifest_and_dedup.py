"""Manifest schema + hashing/dedup tests (acceptance Test F + dedup)."""
import os

import pytest

from backend.analysis.inspection import inspect_model
from backend.services.manifest import build_manifest, validate_manifest
from backend.services.storage import StorageService


def _manifest_for(models_dir):
    r = inspect_model(os.path.join(models_dir, "building_multi.glb"))
    asset = {
        "id": "asset-1", "name": "Building", "file_format": "glb", "file_size": 100,
        "file_hash_sha256": "a" * 64, "source_provider": "sample", "source_external_id": "x",
        "source_url": "file://x", "author": "A", "category": "Architecture",
        "sub_category": "Building", "tags": ["wall"], "created_at": "2026-12-11T00:00:00Z",
    }
    lic = {
        "license_name": "CC BY 4.0", "spdx_id": "CC-BY-4.0", "license_url": "u", "group": "A",
        "commercial_use": True, "non_commercial_restriction": False, "attribution_required": True,
        "modification_allowed": True, "redistribution_allowed": True, "share_alike_required": False,
        "download_permission": "allowed", "license_evidence": "api", "verification_status": "verified",
        "verification_timestamp": None,
    }
    return build_manifest(asset=asset, inspection=r, license=lic,
                          files=[{"kind": "source", "path": "p", "size": 100}],
                          preview={"glb_path": "x", "thumbnail_path": None},
                          generated_at="2026-12-11T00:00:00Z")


def test_valid_manifest_passes_schema(models_dir):
    assert validate_manifest(_manifest_for(models_dir)) == []


def test_manifest_missing_required_field_fails(models_dir):
    m = _manifest_for(models_dir)
    del m["geometry_metrics"]
    errs = validate_manifest(m)
    assert any("geometry_metrics" in e for e in errs)


def test_manifest_bad_license_group_fails(models_dir):
    m = _manifest_for(models_dir)
    m["license"]["group"] = "Z"
    assert len(validate_manifest(m)) > 0


def test_sha256_deterministic(models_dir):
    p = os.path.join(models_dir, "cube.glb")
    h1 = StorageService.sha256_file(p)
    h2 = StorageService.sha256_file(p)
    assert h1 == h2 and len(h1) == 64


def test_sha256_differs_for_different_files(models_dir):
    a = StorageService.sha256_file(os.path.join(models_dir, "cube.glb"))
    b = StorageService.sha256_file(os.path.join(models_dir, "building_multi.glb"))
    assert a != b
