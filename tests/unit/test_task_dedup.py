"""Import task de-duplication + orphan recovery tests."""
from backend.repositories.task_repository import TaskRepository
from backend.tasks.queue import enqueue_asset_import


def test_import_dedup_returns_same_task(db_session):
    # clear any leftover active tasks so the test is deterministic
    TaskRepository(db_session).requeue_orphans()
    a = enqueue_asset_import(db_session, "sample", "cube", name="Cube")
    b = enqueue_asset_import(db_session, "sample", "cube", name="Cube")
    assert a.id == b.id
    assert (a.payload or {}).get("name") == "Cube"


def test_requeue_orphans_resets_running(db_session):
    repo = TaskRepository(db_session)
    t = repo.create("asset_import", {"provider_id": "p", "external_id": "e"})
    t.status = "running"
    t.progress = 25
    db_session.commit()
    n = repo.requeue_orphans()
    got = repo.get(t.id)
    assert n >= 1
    assert got.status == "queued" and got.progress == 0
