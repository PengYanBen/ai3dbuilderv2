"""Pytest configuration.

IMPORTANT: env vars are set at import time (before any backend module is
imported) so the SQLAlchemy engine binds to an isolated temporary database.
"""
from __future__ import annotations

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="a3dl_test_")
os.environ["A3DL_DATA_DIR"] = _TMP
os.environ["A3DL_DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["A3DL_WORKER_ENABLED"] = "false"

import pytest  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _init_db():
    from backend.database import init_db
    init_db()
    yield


@pytest.fixture(scope="session")
def models_dir():
    """Generate a realistic fixture dataset once per test session."""
    import numpy as np
    import trimesh

    d = os.path.join(os.path.dirname(__file__), "fixtures", "models")
    os.makedirs(d, exist_ok=True)

    # simple cube
    cube = trimesh.creation.box(extents=(2, 2, 2))
    cube.export(os.path.join(d, "cube.glb"))

    # multi-mesh building
    scene = trimesh.Scene()
    floor = trimesh.creation.box(extents=(6, 0.2, 6))
    scene.add_geometry(floor, geom_name="Floor")
    for i, (x, z) in enumerate([(0, -3), (0, 3), (-3, 0), (3, 0)]):
        w = trimesh.creation.box(extents=(6, 3, 0.2))
        w.apply_translation([x, 1.6, z])
        scene.add_geometry(w, geom_name=f"Wall_{i}")
    roof = trimesh.creation.box(extents=(6.4, 0.2, 6.4))
    roof.apply_translation([0, 3.2, 0])
    scene.add_geometry(roof, geom_name="Roof")
    scene.export(os.path.join(d, "building_multi.glb"))

    # multi-island single mesh
    a = trimesh.creation.box(extents=(1, 1, 1))
    b = trimesh.creation.box(extents=(1, 1, 1))
    b.apply_translation([5, 0, 0])
    trimesh.util.concatenate([a, b]).export(os.path.join(d, "multi_island.obj"))

    # open / non-watertight mesh
    open_mesh = trimesh.creation.box(extents=(2, 2, 2))
    open_mesh.update_faces(np.arange(len(open_mesh.faces) - 2))
    open_mesh.export(os.path.join(d, "open_mesh.stl"))

    # multi-material-ish (two colored boxes concatenated as scene)
    s2 = trimesh.Scene()
    s2.add_geometry(trimesh.creation.box(extents=(1, 1, 1)), geom_name="partA")
    bm = trimesh.creation.box(extents=(1, 1, 1))
    bm.apply_translation([2, 0, 0])
    s2.add_geometry(bm, geom_name="partB")
    s2.export(os.path.join(d, "multi_part.glb"))

    return d


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient
    from backend.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db():
    from backend.database import SessionLocal
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()


@pytest.fixture()
def db_session():
    from backend.database import SessionLocal
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()
