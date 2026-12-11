"""Ingestion service: turn a downloaded/local file into an Asset + analysis.

Responsibilities: hash + dedup, secure source storage, per-asset license
record (with evidence + verification state), and enqueueing analysis.
"""
from __future__ import annotations

import os
import zipfile

from sqlalchemy.orm import Session

from backend.licenses.classifier import classify
from backend.providers.base import LicenseInfo
from backend.repositories.asset_repository import AssetRepository
from backend.services.storage import StorageService

MODEL_EXTS = (".glb", ".gltf", ".obj", ".stl", ".ply", ".off", ".3mf", ".dae")


class IngestionError(Exception):
    pass


def _safe_extract_zip(zip_path: str, dest_dir: str) -> None:
    os.makedirs(dest_dir, exist_ok=True)
    base = os.path.abspath(dest_dir)
    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.namelist():
            target = os.path.abspath(os.path.join(dest_dir, member))
            if not target.startswith(base + os.sep) and target != base:
                raise IngestionError(f"zip path traversal detected: {member}")
        zf.extractall(dest_dir)


def resolve_model_file(artifact_path: str) -> str:
    """Given a downloaded artifact (.gltf/.zip/...), return a loadable model file."""
    ext = os.path.splitext(artifact_path)[1].lower()
    if ext == ".zip":
        out_dir = artifact_path + "_extracted"
        _safe_extract_zip(artifact_path, out_dir)
        candidates = []
        for root, _dirs, files in os.walk(out_dir):
            for f in files:
                if f.lower().endswith(MODEL_EXTS):
                    candidates.append(os.path.join(root, f))
        if not candidates:
            raise IngestionError("no model file found inside downloaded archive")
        # prefer gltf/glb, then obj, then others
        priority = {".gltf": 0, ".glb": 1, ".obj": 2, ".fbx": 3, ".stl": 4, ".ply": 5}
        candidates.sort(key=lambda p: priority.get(os.path.splitext(p)[1].lower(), 9))
        return candidates[0]
    return artifact_path


class IngestionService:
    def __init__(self) -> None:
        self.storage = StorageService()

    def _license_fields(self, li: LicenseInfo | None, source_url: str | None,
                        author: str | None, provider: str | None) -> dict:
        if li is None:
            definition = classify(None)
            download_permission = "unknown"
            evidence = None
        else:
            definition = classify(li.name, spdx_hint=li.spdx_id)
            download_permission = li.download_permission
            evidence = li.evidence
        if definition.group in ("D", "E"):
            verification = "unknown"
        elif evidence:
            verification = "verified"
        else:
            verification = "unverified"
        return {
            "license_name": definition.name, "spdx_id": definition.spdx_id,
            "license_url": definition.url, "commercial_use": definition.commercial_use,
            "non_commercial_restriction": definition.non_commercial_restriction,
            "attribution_required": definition.attribution_required,
            "modification_allowed": definition.modification_allowed,
            "redistribution_allowed": definition.redistribution_allowed,
            "share_alike_required": definition.share_alike_required,
            "group": definition.group, "source_url": source_url, "author": author,
            "provider": provider, "download_permission": download_permission,
            "license_evidence": evidence, "verification_status": verification,
        }

    def ingest_local_file(
        self, db: Session, file_path: str, *,
        name: str, provider: str | None = None, external_id: str | None = None,
        source_url: str | None = None, author: str | None = None,
        license_info: LicenseInfo | None = None, enqueue: bool = True,
    ) -> tuple[object, bool]:
        """Ingest a local model file. Returns (asset, is_duplicate)."""
        repo = AssetRepository(db)
        if not os.path.isfile(file_path):
            raise IngestionError(f"file not found: {file_path}")

        sha256 = self.storage.sha256_file(file_path)
        existing = repo.get_by_hash(sha256)
        if existing:
            return existing, True

        size = os.path.getsize(file_path)
        fmt = os.path.splitext(file_path)[1].lower().lstrip(".")
        lic = self._license_fields(license_info, source_url, author, provider)

        asset = repo.create(
            name=name, original_filename=os.path.basename(file_path), file_format=fmt,
            file_size=size, file_hash_sha256=sha256, source_provider=provider,
            source_external_id=external_id, source_url=source_url, author=author,
            unit="metre", coordinate_system="right-handed, Y-up (glTF convention)",
            status="imported", license_spdx=lic["spdx_id"], license_group=lic["group"],
            commercial_use=lic["commercial_use"],
        )
        # store source (never overwrite originals)
        dest = self.storage.copy_into_source(asset.id, file_path)
        dest_rel = self.storage.rel_path(dest)
        repo.add_file(asset.id, "source", dest_rel, size=size, sha256=sha256, file_format=fmt)
        # license record
        repo.set_license_record(asset.id, **lic)

        if enqueue:
            from backend.tasks.queue import enqueue_model_inspection
            enqueue_model_inspection(db, asset.id)
        return asset, False
