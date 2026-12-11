"""Resource discovery API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.repositories.task_repository import TaskRepository
from backend.schemas.api import DiscoveryImportRequest, DiscoverySearchRequest, ImportResponse, TaskOut
from backend.services.discovery_service import DiscoveryError, DiscoveryService

router = APIRouter(prefix="/api/discovery", tags=["discovery"])
_service = DiscoveryService()


@router.post("/search")
def search(req: DiscoverySearchRequest):
    try:
        return {"provider_id": req.provider_id, "query": req.query,
                "results": _service.search(req.provider_id, req.query, req.filters)}
    except DiscoveryError as exc:
        raise HTTPException(404, str(exc))


@router.get("/tasks", response_model=list[TaskOut])
def discovery_tasks(db: Session = Depends(get_db)):
    tasks, _ = TaskRepository(db).list(type="asset_import", limit=100)
    return tasks


@router.get("/{external_id}")
def get_external(external_id: str, provider_id: str = Query(...)):
    try:
        return _service.get_metadata(provider_id, external_id)
    except DiscoveryError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"provider error: {exc}")


@router.post("/import", response_model=ImportResponse)
def import_external(req: DiscoveryImportRequest, db: Session = Depends(get_db)):
    try:
        result = _service.import_candidate(db, req.provider_id, req.external_id)
    except DiscoveryError as exc:
        raise HTTPException(404, str(exc))
    return ImportResponse(**result)
