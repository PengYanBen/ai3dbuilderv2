"""Task queue helpers (DB-backed)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.models import Task
from backend.repositories.task_repository import TaskRepository

TASK_MODEL_INSPECTION = "model_inspection"
TASK_ASSET_IMPORT = "asset_import"


def enqueue_model_inspection(db: Session, asset_id: str) -> Task:
    return TaskRepository(db).create(
        TASK_MODEL_INSPECTION, {"asset_id": asset_id}, asset_id=asset_id,
        max_attempts=get_settings().task_max_attempts,
    )


def enqueue_asset_import(db: Session, provider_id: str, external_id: str,
                         name: str | None = None) -> Task:
    """Enqueue an import task, de-duplicating against an active one for the same asset."""
    repo = TaskRepository(db)
    existing = repo.find_active_import(provider_id, external_id)
    if existing is not None:
        return existing
    return repo.create(
        TASK_ASSET_IMPORT,
        {"provider_id": provider_id, "external_id": external_id, "name": name},
        max_attempts=get_settings().task_max_attempts,
    )
