"""Analysis service — runs the inspection pipeline and persists everything.

Turns one source file into: AnalysisResult (DB row + detail JSON), Component /
Material / SpatialRelation / Connector rows, a preview GLB, a thumbnail, and a
validated manifest.json. Keeps DB and manifest consistent (same source data).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.analysis.inspection import inspect_model
from backend.repositories.asset_repository import AssetRepository
from backend.services import preview as preview_mod
from backend.services.manifest import build_manifest, validate_manifest
from backend.services.storage import StorageService


class AnalysisError(Exception):
    pass


def _iso(dt) -> str | None:
    return dt.isoformat() if dt else None


class AnalysisService:
    def __init__(self) -> None:
        self.storage = StorageService()

    def _source_file(self, repo: AssetRepository, asset_id: str) -> str:
        files = repo.list_files(asset_id)
        src = [f for f in files if f.kind == "source"]
        if not src:
            raise AnalysisError(f"asset {asset_id} has no source file")
        abs_path = self.storage.abs_path(src[0].path)
        if not abs_path or not abs_path.exists():
            raise AnalysisError(f"source file missing for {asset_id}")
        return str(abs_path)

    def analyze_asset(self, db: Session, asset_id: str, progress_cb=None) -> dict:
        repo = AssetRepository(db)
        asset = repo.get(asset_id)
        if asset is None:
            raise AnalysisError(f"asset {asset_id} not found")

        def tick(p, msg=None):
            if progress_cb:
                progress_cb(p, msg)

        tick(5, "locating source")
        source_path = self._source_file(repo, asset_id)
        repo.update(asset, status="analyzing")

        tick(15, "loading + inspecting model")
        inspection = inspect_model(source_path, name=asset.name,
                                   source_tags=[t.name for t in repo.list_tags(asset_id)])

        tick(55, "persisting components/materials/relations")
        repo.clear_analysis_children(asset_id)
        for c in inspection.components:
            repo.add_component(
                asset_id, node_id=c["node_id"], object_name=c.get("object_name"),
                mesh_name=c.get("mesh_name"), component_type=c.get("component_type"),
                bbox=c.get("bounding_box"), position=c.get("position"), rotation=c.get("rotation"),
                scale=c.get("scale"), dimensions=c.get("dimensions"),
                vertex_count=c.get("vertex_count", 0), triangle_count=c.get("triangle_count", 0),
                material_ids=c.get("material_ids"), connected_component_ids=c.get("connected_component_ids"),
                parent_id=c.get("parent_id"), child_ids=c.get("child_ids"),
                semantic_role=c.get("semantic_role", "UNKNOWN"), confidence=c.get("confidence", 0.0),
            )
        for m in inspection.materials:
            repo.add_material(
                asset_id, material_index=m.get("material_index", 0), name=m.get("name"),
                base_color=m.get("base_color"), metallic=m.get("metallic"), roughness=m.get("roughness"),
                alpha_mode=m.get("alpha_mode"), normal_map=m.get("normal_map"),
                texture_maps=m.get("texture_maps"), uv_layers=m.get("uv_layers"), uv_islands=m.get("uv_islands"),
            )
        repo.commit()
        # map component_id -> db component id (by node order) for spatial relations
        comp_ids = {c["component_id"]: dbc.id for c, dbc in
                    zip(inspection.components, repo.list_components(asset_id))}
        for e in inspection.spatial_graph.get("edges", []):
            repo.add_spatial_relation(
                asset_id, source_component_id=comp_ids.get(e["source"], e["source"]),
                target_component_id=comp_ids.get(e["target"], e["target"]),
                relationship_type=e["relationship"], evidence=e.get("evidence"), confidence=e.get("confidence", 0.0),
            )
        for cn in inspection.connectors:
            repo.add_connector(
                asset_id, component_id=comp_ids.get(cn.get("component_id"), cn.get("component_id")),
                connection_position=cn.get("connection_position"), connection_direction=cn.get("connection_direction"),
                connection_normal=cn.get("connection_normal"), connection_width=cn.get("connection_width"),
                connection_height=cn.get("connection_height"), connection_shape=cn.get("connection_shape"),
                connection_type=cn.get("connection_type"),
                compatible_component_types=cn.get("compatible_component_types"),
                rotation_constraints=cn.get("rotation_constraints"), tolerance=cn.get("tolerance"),
                detected_by=cn.get("detected_by", "rule"), confidence=cn.get("confidence", 0.0),
                confirmed=bool(cn.get("confirmed", False)),
            )
        repo.commit()

        tick(70, "generating preview + thumbnail")
        asset_dir = self.storage.ensure_asset_dirs(asset_id)
        glb_abs = asset_dir / "preview" / "preview.glb"
        thumb_abs = asset_dir / "thumbnails" / "thumbnail.png"
        preview_error = None
        try:
            preview_tri = preview_mod.export_preview_glb(source_path, str(glb_abs))
        except Exception as exc:  # noqa: BLE001
            preview_tri = None
            preview_error = str(exc)
            glb_abs = None
        try:
            preview_mod.render_thumbnail(source_path, str(thumb_abs))
            thumb_rel = self.storage.rel_path(thumb_abs)
        except Exception:
            thumb_rel = None

        glb_rel = self.storage.rel_path(glb_abs) if glb_abs and glb_abs.exists() else None
        preview_dict = {"glb_path": glb_rel, "thumbnail_path": thumb_rel,
                        "low_poly_glb_path": None, "triangle_count": preview_tri}

        tick(82, "writing analysis detail + manifest")
        # heavy detail on disk
        detail = {
            "geometry_metrics": inspection.geometry_metrics, "shape_features": inspection.shape_features,
            "topology": inspection.topology, "components": inspection.components,
            "materials": inspection.materials, "spatial_graph": inspection.spatial_graph,
            "connectors": inspection.connectors, "semantic_classification": inspection.semantic_classification,
            "reconstruction_profile": inspection.reconstruction_profile,
            "engine_version": inspection.engine_version, "algorithm_versions": inspection.algorithm_versions,
            "unit": inspection.unit, "coordinate_system": inspection.coordinate_system,
            "warnings": inspection.warnings,
        }
        detail_abs = asset_dir / "analysis" / "full.json"
        detail_abs.write_text(json.dumps(detail, indent=2, default=str))
        detail_rel = self.storage.rel_path(detail_abs)

        # auto tags from classification
        cls = inspection.semantic_classification
        auto_tags = list(cls.get("semantic_tags") or [])
        if cls.get("sub_category"):
            auto_tags.append(cls["sub_category"].lower())
        repo.replace_auto_tags(asset_id, sorted(set(auto_tags)), confidence=cls.get("confidence"))

        # update asset core fields
        gm = inspection.geometry_metrics
        lic = repo.get_license_record(asset_id)
        repo.update(
            asset, status="analyzed", triangle_count=gm.get("triangle_count"),
            category=cls.get("main_category"), sub_category=cls.get("sub_category"),
            preview_glb_path=glb_rel, thumbnail_path=thumb_rel,
            license_group=(lic.group if lic else asset.license_group),
            commercial_use=(lic.commercial_use if lic else asset.commercial_use),
        )

        # analysis result row
        repo.add_analysis(
            asset_id, kind="full", file_hash_sha256=asset.file_hash_sha256,
            engine_version=inspection.engine_version, algorithm_versions=inspection.algorithm_versions,
            summary={"triangle_count": gm.get("triangle_count"), "component_count": len(inspection.components),
                     "main_category": cls.get("main_category"), "classification_confidence": cls.get("confidence")},
            detail_path=detail_rel,
        )

        # manifest
        asset_dict = {
            "id": asset.id, "name": asset.name, "original_filename": asset.original_filename,
            "file_format": asset.file_format, "file_size": asset.file_size,
            "file_hash_sha256": asset.file_hash_sha256, "source_provider": asset.source_provider,
            "source_external_id": asset.source_external_id, "source_url": asset.source_url,
            "author": asset.author, "category": asset.category, "sub_category": asset.sub_category,
            "tags": [t.name for t in repo.list_tags(asset_id)], "created_at": _iso(asset.created_at),
        }
        license_dict = {
            "license_name": lic.license_name if lic else "Unknown",
            "spdx_id": lic.spdx_id if lic else None, "license_url": lic.license_url if lic else None,
            "group": lic.group if lic else "D", "commercial_use": lic.commercial_use if lic else None,
            "non_commercial_restriction": lic.non_commercial_restriction if lic else False,
            "attribution_required": lic.attribution_required if lic else False,
            "modification_allowed": lic.modification_allowed if lic else None,
            "redistribution_allowed": lic.redistribution_allowed if lic else None,
            "share_alike_required": lic.share_alike_required if lic else False,
            "download_permission": lic.download_permission if lic else "unknown",
            "license_evidence": lic.license_evidence if lic else None,
            "verification_status": lic.verification_status if lic else "unknown",
            "verification_timestamp": _iso(lic.verification_timestamp) if lic else None,
        }
        files_payload = [{"kind": f.kind, "path": f.path, "size": f.size} for f in repo.list_files(asset_id)]
        manifest = build_manifest(
            asset=asset_dict, inspection=inspection, license=license_dict, files=files_payload,
            preview=preview_dict, processing_status="analyzed",
            stage_errors=([preview_error] if preview_error else []),
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        errs = validate_manifest(manifest)
        manifest_abs = asset_dir / "manifest.json"
        manifest_abs.write_text(json.dumps(manifest, indent=2, default=str))
        manifest_rel = self.storage.rel_path(manifest_abs)
        repo.update(asset, manifest_path=manifest_rel)

        tick(100, "done")
        return {
            "asset_id": asset_id, "status": "analyzed", "triangle_count": gm.get("triangle_count"),
            "components": len(inspection.components), "materials": len(inspection.materials),
            "spatial_edges": len(inspection.spatial_graph.get("edges", [])),
            "main_category": cls.get("main_category"),
            "manifest_valid": len(errs) == 0, "manifest_errors": errs,
            "preview_glb": glb_rel, "thumbnail": thumb_rel, "manifest_path": manifest_rel,
            "preview_error": preview_error,
        }
