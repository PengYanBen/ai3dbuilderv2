"""Task repository: durable background-task queue backed by the DB."""
from __future__ import annotations

from datetime import datetime, timezone

from backend.models import Task
from backend.repositories.base import BaseRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


_ACTIVE_STATUSES = ("queued", "running", "retrying")


class TaskRepository(BaseRepository):
    def create(self, type: str, payload: dict | None = None, *, asset_id: str | None = None,
               max_attempts: int = 3) -> Task:
        t = Task(type=type, payload=payload or {}, asset_id=asset_id, max_attempts=max_attempts)
        self.db.add(t)
        self.db.commit()
        self.db.refresh(t)
        return t

    def get(self, task_id: str) -> Task | None:
        return self.db.get(Task, task_id)

    def list(self, *, status: str | None = None, type: str | None = None,
             offset: int = 0, limit: int = 50) -> tuple[list[Task], int]:
        q = self.db.query(Task)
        if status:
            q = q.filter(Task.status == status)
        if type:
            q = q.filter(Task.type == type)
        total = q.count()
        items = q.order_by(Task.created_at.desc()).offset(offset).limit(limit).all()
        return items, total

    def find_active_import(self, provider_id: str, external_id: str) -> Task | None:
        """Return an existing queued/running import task for the same asset, if any.

        Prevents the same asset being enqueued many times when the user clicks
        Import repeatedly.
        """
        rows = (
            self.db.query(Task)
            .filter(Task.type == "asset_import", Task.status.in_(_ACTIVE_STATUSES))
            .order_by(Task.created_at.desc())
            .all()
        )
        for t in rows:
            p = t.payload or {}
            if p.get("provider_id") == provider_id and p.get("external_id") == external_id:
                return t
        return None

    def requeue_orphans(self) -> int:
        """Re-queue tasks left 'running' by a previous process (crash/restart).

        Without this, a task interrupted at e.g. 25% would appear stuck forever
        because the worker only claims 'queued' tasks.
        """
        rows = self.db.query(Task).filter(Task.status == "running").all()
        for t in rows:
            t.status = "queued"
            t.progress = 0
            t.started_at = None
            t.logs = (t.logs or "") + f"[{_utcnow().isoformat()}] requeued (orphaned running task recovered)\n"
        self.db.commit()
        return len(rows)

    def claim_next(self) -> Task | None:
        """Atomically-ish grab the oldest queued task and mark it running."""
        t = (
            self.db.query(Task)
            .filter(Task.status == "queued")
            .order_by(Task.created_at.asc())
            .first()
        )
        if t is None:
            return None
        t.status = "running"
        t.started_at = _utcnow()
        t.attempts += 1
        self.db.commit()
        self.db.refresh(t)
        return t

    def set_progress(self, task: Task, progress: int, log: str | None = None) -> None:
        task.progress = max(0, min(100, int(progress)))
        if log:
            task.logs = (task.logs or "") + f"[{_utcnow().isoformat()}] {log}\n"
        self.db.commit()

    def finish(self, task: Task, *, status: str, result: dict | None = None,
               error: str | None = None, log: str | None = None) -> None:
        task.status = status
        task.result = result
        task.error = error
        if log:
            task.logs = (task.logs or "") + f"[{_utcnow().isoformat()}] {log}\n"
        if status in ("succeeded", "failed", "canceled"):
            task.finished_at = _utcnow()
            task.progress = 100 if status == "succeeded" else task.progress
        self.db.commit()

    def retry(self, task: Task) -> Task:
        task.status = "queued"
        task.error = None
        task.progress = 0
        task.started_at = None
        task.finished_at = None
        self.db.commit()
        self.db.refresh(task)
        return task
