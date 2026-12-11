"""FastAPI application entry point.

Run with:  uvicorn backend.main:app --reload
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api import assets, discovery, licenses, providers, system, tasks
from backend.config import get_settings
from backend.database import SessionLocal, init_db

settings = get_settings()


def _seed_providers() -> None:
    from backend.models import Provider
    from backend.providers import registry
    db = SessionLocal()
    try:
        for p in registry.all_providers():
            row = db.get(Provider, p.provider_id)
            if row is None:
                db.add(Provider(id=p.provider_id, display_name=p.provider_name(), enabled=True))
            else:
                row.display_name = p.provider_name()
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _seed_providers()
    worker = None
    if settings.worker_enabled:
        from backend.tasks.worker import TaskWorker
        worker = TaskWorker()
        worker.start()
    yield
    if worker:
        worker.stop()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Local 3D Asset Collection, Intelligence & Management Platform (V1)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(assets.router)
app.include_router(discovery.router)
app.include_router(providers.router)
app.include_router(licenses.router)
app.include_router(tasks.router)
app.include_router(system.router)

# Serve generated previews/thumbnails/manifests. Local-dev only.
try:
    app.mount("/files", StaticFiles(directory=str(settings.data_dir)), name="files")
except Exception:  # noqa: BLE001
    pass


@app.get("/")
def root():
    return {"app": settings.app_name, "version": settings.app_version,
            "docs": "/docs", "api": "/api/system/health"}
