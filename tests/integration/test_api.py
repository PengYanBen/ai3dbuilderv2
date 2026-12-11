"""API integration tests (acceptance: real backend data, not mocks)."""
import os


def test_health(client):
    r = client.get("/api/system/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_providers_listed(client):
    r = client.get("/api/providers")
    assert r.status_code == 200
    ids = {p["provider_id"] for p in r.json()}
    assert "sample" in ids


def test_licenses_catalog(client):
    r = client.get("/api/licenses")
    assert r.status_code == 200 and len(r.json()) >= 10


def test_discovery_search_license_groups(client):
    r = client.post("/api/discovery/search", json={"provider_id": "sample", "query": ""})
    assert r.status_code == 200
    results = {x["external_id"]: x for x in r.json()["results"]}
    assert results["cube"]["license"]["group"] == "A"
    assert results["multi_island"]["license"]["group"] == "B"
    assert results["open_mesh"]["license"]["group"] == "D"
    # unknown license must require manual review, never auto import
    assert results["open_mesh"]["decision"] == "manual_review"
    assert results["cube"]["decision"] == "auto_import"


def test_import_analyze_manifest(client, db_session, models_dir):
    from backend.services.analysis_service import AnalysisService

    path = os.path.join(models_dir, "building_multi.glb")
    with open(path, "rb") as fh:
        resp = client.post(
            "/api/assets/import",
            files={"file": ("building_multi.glb", fh, "model/gltf-binary")},
            data={"name": "API Bldg", "license_name": "CC BY 4.0", "provider": "upload"},
        )
    assert resp.status_code == 201, resp.text
    aid = resp.json()["id"]

    # analyze synchronously with the same DB
    AnalysisService().analyze_asset(db_session, aid)

    det = client.get(f"/api/assets/{aid}").json()
    assert det["status"] == "analyzed"
    assert len(det["components"]) == 6
    assert det["license"]["commercial_use"] is True

    man = client.get(f"/api/assets/{aid}/manifest")
    assert man.status_code == 200
    assert man.json()["schema_version"] == "1.0.0"
    assert man.json()["license"]["group"] == "A"


def test_list_assets_filters(client):
    r = client.get("/api/assets", params={"limit": 10})
    assert r.status_code == 200
    body = r.json()
    assert "items" in body and "total" in body


def test_assets_404(client):
    assert client.get("/api/assets/does-not-exist").status_code == 404


def test_task_queue_claim_finish(db_session):
    from backend.models import Task
    from backend.repositories.task_repository import TaskRepository

    repo = TaskRepository(db_session)
    # isolate from other tests' leftover queued tasks (worker disabled in tests)
    db_session.query(Task).filter(Task.status == "queued").update({"status": "canceled"})
    db_session.commit()
    t = repo.create("model_inspection", {"asset_id": "x"}, max_attempts=2)
    claimed = repo.claim_next()
    assert claimed is not None and claimed.id == t.id and claimed.status == "running"
    repo.finish(claimed, status="succeeded", result={"ok": True})
    assert repo.get(t.id).status == "succeeded"
