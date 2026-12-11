"""Background task worker.

A single daemon thread polls the DB task queue and executes handlers with
progress, logging, failure capture and bounded retries. Model analysis never
blocks web requests because it always runs here. On startup it re-queues any
tasks left 'running' by a previous process (see ``requeue_orphans``).
"""
from __future__ import annotations

import threading
import time
import traceback

from backend.config import get_settings
from backend.database import SessionLocal
from backend.repositories.task_repository import TaskRepository
from backend.tasks.queue import TASK_ASSET_IMPORT, TASK_MODEL_INSPECTION


class TaskWorker(threading.Thread):
    def __init__(self) -> None:
        super().__init__(daemon=True, name="task-worker")
        self.settings = get_settings()
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    # --- handlers ----------------------------------------------------------
    def _handle_model_inspection(self, db, task, set_progress):
        from backend.services.analysis_service import AnalysisService
        asset_id = task.payload.get("asset_id")
        svc = AnalysisService()
        result = svc.analyze_asset(db, asset_id, progress_cb=lambda p, m=None: set_progress(p, m))
        return result

    def _handle_asset_import(self, db, task, set_progress):
        from backend.providers import registry
        from backend.services.analysis_service import AnalysisService
        from backend.services.ingestion_service import IngestionService, resolve_model_file, IngestionError
        import tempfile

        provider_id = task.payload["provider_id"]
        external_id = task.payload["external_id"]
        provider = registry.get(provider_id)
        if provider is None:
            raise IngestionError(f"unknown provider {provider_id}")

        set_progress(10, "fetching metadata")
        meta = provider.get_asset_metadata(external_id)
        set_progress(25, "downloading")
        dl_dir = tempfile.mkdtemp(prefix="dl_", dir=str(self.settings.downloads_dir))
        artifact = provider.download_asset(external_id, dl_dir)
        model_path = resolve_model_file(artifact)
        set_progress(50, "ingesting")
        ing = IngestionService()
        asset, dup = ing.ingest_local_file(
            db, model_path, name=meta.name, provider=provider_id, external_id=external_id,
            source_url=meta.source_url, author=meta.author, license_info=meta.license, enqueue=False,
        )
        task.asset_id = asset.id
        db.commit()
        if dup:
            return {"asset_id": asset.id, "duplicate": True}
        set_progress(65, "analyzing")
        result = AnalysisService().analyze_asset(db, asset.id, progress_cb=lambda p, m=None: set_progress(65 + int(p * 0.35), m))
        return {"asset_id": asset.id, "duplicate": False, "analysis": result}

    # --- loop --------------------------------------------------------------
    def run(self) -> None:
        handlers = {
            TASK_MODEL_INSPECTION: self._handle_model_inspection,
            TASK_ASSET_IMPORT: self._handle_asset_import,
        }
        # Recover tasks stuck in 'running' from a previous process (crash/restart).
        db = SessionLocal()
        try:
            recovered = TaskRepository(db).requeue_orphans()
            if recovered:
                print(f"[task-worker] requeued {recovered} orphaned running task(s)")
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        finally:
            db.close()

        while not self._stop.is_set():
            db = SessionLocal()
            try:
                repo = TaskRepository(db)
                task = repo.claim_next()
                if task is None:
                    db.close()
                    time.sleep(self.settings.worker_poll_interval)
                    continue
                repo.set_progress(task, 1, f"started {task.type}")

                def set_progress(p, msg=None, _repo=repo, _task=task):
                    _repo.set_progress(_task, p, msg)

                handler = handlers.get(task.type)
                try:
                    if handler is None:
                        raise RuntimeError(f"no handler for task type {task.type!r}")
                    result = handler(db, task, set_progress)
                    repo.finish(task, status="succeeded", result=result or {}, log="completed")
                except Exception as exc:  # noqa: BLE001
                    err = f"{exc}\n{traceback.format_exc()}"
                    if task.attempts < task.max_attempts:
                        task.status = "queued"
                        task.error = err[:4000]
                        task.progress = 0
                        task.started_at = None
                        db.commit()
                        repo.set_progress(task, 0, f"attempt {task.attempts} failed, retrying: {exc}")
                    else:
                        repo.finish(task, status="failed", error=err[:4000], log="failed permanently")
                        if task.asset_id:
                            from backend.repositories.asset_repository import AssetRepository
                            a = AssetRepository(db).get(task.asset_id)
                            if a:
                                AssetRepository(db).update(a, status="failed")
            finally:
                db.close()
