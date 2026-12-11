"""Asset API routes."""
from __future__ import annotations

import os
import tempfile

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.licenses.classifier import classify
from backend.providers.base import LicenseInfo
from backend.repositories.asset_repository import AssetRepository
from backend.schemas.api import (
    AssetDetail,
    AssetListResponse,
    AssetSummary,
    ComponentOut,
    LicenseOut,
    LicensePatch,
    TagOut,
    TagPatch,
)
from backend.services.ingestion_service import IngestionService
from backend.services.storage import StorageService

router = APIRouter(prefix="/api/assets", tags=["assets"])
_storage = StorageService()


def _url(rel: str | None) -> str | None:
    return f"/files/{rel}" if rel else None


def _summary(a) -> AssetSummary:
    return AssetSummary(
        id=a.id, name=a.name, category=a.category, sub_category=a.sub_category,
        file_format=a.file_format, file_size=a.file_size, triangle_count=a.triangle_count,
        source_provider=a.source_provider, license_spdx=a.license_spdx, license_group=a.license_group,
        commercial_use=a.commercial_use, status=a.status, favorite=a.favorite,
        thumbnail_url=_url(a.thumbnail_path), created_at=a.created_at,
    )


def _detail(a, repo: AssetRepository) -> AssetDetail:
    lic = repo.get_license_record(a.id)
    comps = repo.list_components(a.id)
    tags = repo.list_tags(a.id)
    return AssetDetail(
        id=a.id, name=a.name, original_filename=a.original_filename, file_format=a.file_format,
        file_size=a.file_size, file_hash_sha256=a.file_hash_sha256, source_provider=a.source_provider,
        source_url=a.source_url, author=a.author, category=a.category, sub_category=a.sub_category,
        status=a.status, favorite=a.favorite, unit=a.unit, coordinate_system=a.coordinate_system,
        triangle_count=a.triangle_count,
        license=LicenseOut.model_validate(lic) if lic else None,
        tags=[TagOut(name=t.name, source=t.source, confidence=t.confidence) for t in tags],
        components=[ComponentOut(component_id=c.id, node_id=c.node_id, object_name=c.object_name,
                                 semantic_role=c.semantic_role, confidence=c.confidence,
                                 bounding_box=c.bbox, position=c.position, dimensions=c.dimensions,
                                 vertex_count=c.vertex_count, triangle_count=c.triangle_count,
                                 material_ids=c.material_ids) for c in comps],
        thumbnail_url=_url(a.thumbnail_path), preview_glb_url=_url(a.preview_glb_path),
        manifest_url=_url(a.manifest_path), created_at=a.created_at, updated_at=a.updated_at,
    )


@router.get("", response_model=AssetListResponse)
def list_assets(
    db: Session = Depends(get_db),
    search: str | None = None, status: str | None = None, category: str | None = None,
    provider: str | None = None, license_group: str | None = None, file_format: str | None = None,
    commercial: bool | None = None, tag: str | None = None,
    min_triangles: int | None = None, max_triangles: int | None = None,
    min_size: int | None = None, max_size: int | None = None, favorite: bool | None = None,
    sort: str = "created_at", order: str = "desc",
    offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
):
    repo = AssetRepository(db)
    items, total = repo.list(
        search=search, status=status, category=category, provider=provider,
        license_group=license_group, file_format=file_format, commercial=commercial, tag=tag,
        min_triangles=min_triangles, max_triangles=max_triangles, min_size=min_size, max_size=max_size,
        favorite=favorite, sort=sort, order=order, offset=offset, limit=limit,
    )
    return AssetListResponse(items=[_summary(a) for a in items], total=total, offset=offset, limit=limit)


@router.get("/{asset_id}", response_model=AssetDetail)
def get_asset(asset_id: str, db: Session = Depends(get_db)):
    repo = AssetRepository(db)
    a = repo.get(asset_id)
    if not a:
        raise HTTPException(404, "asset not found")
    return _detail(a, repo)


@router.post("/import", response_model=AssetDetail, status_code=201)
async def import_asset(
    file: UploadFile = File(...),
    name: str = Form(...),
    license_name: str | None = Form(None),
    provider: str | None = Form(None),
    author: str | None = Form(None),
    source_url: str | None = Form(None),
    db: Session = Depends(get_db),
):
    suffix = os.path.splitext(file.filename or "")[1]
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        content = await file.read()
        if len(content) > 500 * 1024 * 1024:
            raise HTTPException(413, "file too large")
        tmp.write(content)
        tmp.close()
        li = LicenseInfo(name=license_name, spdx_id=classify(license_name).spdx_id,
                         url=None, commercial_use=classify(license_name).commercial_use,
                         download_permission="allowed", evidence="user upload") if license_name else None
        asset, dup = IngestionService().ingest_local_file(
            db, tmp.name, name=name, provider=provider, author=author, source_url=source_url,
            license_info=li, enqueue=True,
        )
        repo = AssetRepository(db)
        return _detail(repo.get(asset.id), repo)
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


@router.delete("/{asset_id}", status_code=204)
def delete_asset(asset_id: str, db: Session = Depends(get_db)):
    repo = AssetRepository(db)
    a = repo.get(asset_id)
    if not a:
        raise HTTPException(404, "asset not found")
    _storage.delete_asset(asset_id)
    repo.delete(a)
    return None


@router.get("/{asset_id}/manifest")
def get_manifest(asset_id: str, db: Session = Depends(get_db)):
    import json
    repo = AssetRepository(db)
    a = repo.get(asset_id)
    if not a or not a.manifest_path:
        raise HTTPException(404, "manifest not found")
    path = _storage.abs_path(a.manifest_path)
    if not path or not path.exists():
        raise HTTPException(404, "manifest file missing")
    return json.loads(path.read_text())


@router.get("/{asset_id}/components", response_model=list[ComponentOut])
def get_components(asset_id: str, db: Session = Depends(get_db)):
    repo = AssetRepository(db)
    if not repo.get(asset_id):
        raise HTTPException(404, "asset not found")
    return [ComponentOut(component_id=c.id, node_id=c.node_id, object_name=c.object_name,
                         semantic_role=c.semantic_role, confidence=c.confidence, bounding_box=c.bbox,
                         position=c.position, dimensions=c.dimensions, vertex_count=c.vertex_count,
                         triangle_count=c.triangle_count, material_ids=c.material_ids)
            for c in repo.list_components(asset_id)]


@router.get("/{asset_id}/analysis")
def get_analysis(asset_id: str, db: Session = Depends(get_db)):
    import json
    repo = AssetRepository(db)
    a = repo.get(asset_id)
    if not a:
        raise HTTPException(404, "asset not found")
    latest = repo.latest_analysis(asset_id)
    if not latest:
        raise HTTPException(404, "no analysis yet")
    detail = None
    if latest.detail_path:
        p = _storage.abs_path(latest.detail_path)
        if p and p.exists():
            detail = json.loads(p.read_text())
    return {"summary": latest.summary, "analysis_id": latest.id,
            "engine_version": latest.engine_version, "created_at": latest.created_at, "detail": detail}


@router.post("/{asset_id}/reanalyze", response_model=dict)
def reanalyze(asset_id: str, db: Session = Depends(get_db)):
    from backend.tasks.queue import enqueue_model_inspection
    repo = AssetRepository(db)
    a = repo.get(asset_id)
    if not a:
        raise HTTPException(404, "asset not found")
    repo.update(a, status="queued")
    task = enqueue_model_inspection(db, asset_id)
    return {"task_id": task.id, "status": task.status}


@router.patch("/{asset_id}/tags", response_model=list[TagOut])
def patch_tags(asset_id: str, body: TagPatch, db: Session = Depends(get_db)):
    repo = AssetRepository(db)
    if not repo.get(asset_id):
        raise HTTPException(404, "asset not found")
    for name in body.remove:
        repo.remove_tag(asset_id, name)
    for name in body.add:
        repo.add_tag(asset_id, name, source="manual")
    return [TagOut(name=t.name, source=t.source, confidence=t.confidence) for t in repo.list_tags(asset_id)]
