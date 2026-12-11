"""Task API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.repositories.task_repository import TaskRepository
from backend.schemas.api import TaskListResponse, TaskOut

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=TaskListResponse)
def list_tasks(status: str | None = None, type: str | None = None,
               offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
               db: Session = Depends(get_db)):
    items, total = TaskRepository(db).list(status=status, type=type, offset=offset, limit=limit)
    return TaskListResponse(items=items, total=total)


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: str, db: Session = Depends(get_db)):
    t = TaskRepository(db).get(task_id)
    if not t:
        raise HTTPException(404, "task not found")
    return t


@router.post("/{task_id}/retry", response_model=TaskOut)
def retry_task(task_id: str, db: Session = Depends(get_db)):
    repo = TaskRepository(db)
    t = repo.get(task_id)
    if not t:
        raise HTTPException(404, "task not found")
    return repo.retry(t)
