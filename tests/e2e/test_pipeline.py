"""End-to-end pipeline test (acceptance Test G):
search -> license -> download -> validate -> inspect -> classify -> manifest
-> thumbnail -> GLB preview -> library.
"""
import json
import os

from backend.repositories.asset_repository import AssetRepository
from backend.services.analysis_service import AnalysisService
from backend.services.ingestion_service import IngestionService
from backend.services.manifest import validate_manifest


def test_full_pipeline_with_sample_provider(db_session, models_dir):
    from backend.database import SessionLocal  # noqa

    # 1) discovery: provider search yields candidates with license decisions
    from backend.providers import registry
    from backend.services.discovery_service import DiscoveryService
    sp = registry.get("sample")
    cands = {c.external_id: c for c in sp.search_assets("multi_part")}
    assert "multi_part" in cands
    meta = cands["multi_part"]
    assert meta.license is not None

    # 2) ingest (simulating download -> local file)
    src = os.path.join(models_dir, "multi_part.glb")
    asset, dup = IngestionService().ingest_local_file(
        db_session, src, name="Multi Part", provider="sample", external_id="multi_part",
        source_url="file://x", author="fixtures", license_info=meta.license, enqueue=False,
    )
    assert dup is False

    # 3) analysis
    res = AnalysisService().analyze_asset(db_session, asset.id)
    assert res["status"] == "analyzed"
    assert res["manifest_valid"] is True, res["manifest_errors"]
    assert res["components"] == 2

    # 4) artifacts on disk
    repo = AssetRepository(db_session)
    a = repo.get(asset.id)
    from backend.services.storage import StorageService
    st = StorageService()
    glb = st.abs_path(a.preview_glb_path)
    thumb = st.abs_path(a.thumbnail_path)
    man = st.abs_path(a.manifest_path)
    assert glb.exists() and thumb.exists() and man.exists()

    # 5) manifest valid on disk + consistent with DB
    m = json.loads(man.read_text())
    assert validate_manifest(m) == []
    assert m["asset_id"] == asset.id
    assert len(m["components"]) == 2

    # 6) dedup: re-ingesting same bytes returns same asset
    asset2, dup2 = IngestionService().ingest_local_file(
        db_session, src, name="dup", provider="sample", external_id="multi_part",
        license_info=meta.license, enqueue=False,
    )
    assert dup2 is True and asset2.id == asset.id


def test_unknown_license_blocked_from_auto(db_session, models_dir):
    """open_mesh fixture is Unknown license -> discovery must not auto import."""
    from backend.services.discovery_service import DiscoveryService
    svc = DiscoveryService()
    result = svc.import_candidate(db_session, "sample", "open_mesh")
    assert result["action"] in ("manual_review", "blocked")
    assert result["action"] != "auto_import"
