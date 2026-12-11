"""System API routes: health, storage, statistics."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.services.statistics_service import StatisticsService

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/health")
def health():
    s = get_settings()
    return {"status": "ok", "app": s.app_name, "version": s.app_version}


@router.get("/storage")
def storage(db: Session = Depends(get_db)):
    return StatisticsService().storage(db)


@router.get("/statistics")
def statistics(db: Session = Depends(get_db)):
    return StatisticsService().statistics(db)
