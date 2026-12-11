"""License API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.licenses import catalog
from backend.repositories.asset_repository import AssetRepository
from backend.schemas.api import LicensePatch

router = APIRouter(prefix="/api", tags=["licenses"])


@router.get("/licenses")
def list_licenses():
    return [d.to_dict() for d in catalog.all_licenses()]


@router.get("/licenses/{license_id}")
def get_license(license_id: str):
    d = catalog.get(license_id)
    if not d:
        raise HTTPException(404, "license not found in catalog")
    return d.to_dict()


@router.patch("/assets/{asset_id}/license")
def patch_license(asset_id: str, body: LicensePatch, db: Session = Depends(get_db)):
    repo = AssetRepository(db)
    asset = repo.get(asset_id)
    if not asset:
        raise HTTPException(404, "asset not found")
    rec = repo.get_license_record(asset_id)
    if rec is None:
        raise HTTPException(404, "license record not found")
    updates = {}
    for field in ("license_name", "spdx_id", "commercial_use", "verification_status", "license_evidence"):
        val = getattr(body, field)
        if val is not None:
            old = getattr(rec, field)
            updates[field] = val
            repo.add_license_history(asset_id, field=field, old_value=old, new_value=val,
                                     changed_by=body.changed_by, note=body.note)
    if updates:
        repo.set_license_record(asset_id, **updates)
        if "commercial_use" in updates:
            repo.update(asset, commercial_use=updates["commercial_use"])
    return {"asset_id": asset_id, "updated_fields": list(updates.keys())}
