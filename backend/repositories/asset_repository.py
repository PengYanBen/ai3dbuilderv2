"""Asset repository: assets, files, tags, components, materials, spatial,
connectors, analyses and license records."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select

from backend.models import (
    AnalysisResult,
    Asset,
    AssetFile,
    Component,
    Connector,
    LicenseHistory,
    LicenseRecord,
    Material,
    SpatialRelation,
    Tag,
    TagHistory,
)
from backend.repositories.base import BaseRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AssetRepository(BaseRepository):
    # --- CRUD --------------------------------------------------------------
    def create(self, **fields) -> Asset:
        asset = Asset(**fields)
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)
        return asset

    def get(self, asset_id: str) -> Asset | None:
        return self.db.get(Asset, asset_id)

    def get_by_hash(self, sha256: str) -> Asset | None:
        return self.db.query(Asset).filter(Asset.file_hash_sha256 == sha256).first()

    def get_by_external(self, provider: str, external_id: str) -> Asset | None:
        return (
            self.db.query(Asset)
            .filter(Asset.source_provider == provider, Asset.source_external_id == external_id)
            .first()
        )

    def update(self, asset: Asset, **fields) -> Asset:
        for k, v in fields.items():
            setattr(asset, k, v)
        asset.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(asset)
        return asset

    def delete(self, asset: Asset) -> None:
        self.db.delete(asset)
        self.db.commit()

    def list(
        self,
        *,
        search: str | None = None,
        status: str | None = None,
        category: str | None = None,
        provider: str | None = None,
        license_group: str | None = None,
        file_format: str | None = None,
        commercial: bool | None = None,
        tag: str | None = None,
        min_triangles: int | None = None,
        max_triangles: int | None = None,
        min_size: int | None = None,
        max_size: int | None = None,
        favorite: bool | None = None,
        sort: str = "created_at",
        order: str = "desc",
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Asset], int]:
        q = self.db.query(Asset)
        if search:
            like = f"%{search}%"
            q = q.filter(Asset.name.ilike(like))
        if status:
            q = q.filter(Asset.status == status)
        if category:
            q = q.filter(Asset.category == category)
        if provider:
            q = q.filter(Asset.source_provider == provider)
        if license_group:
            q = q.filter(Asset.license_group == license_group)
        if file_format:
            q = q.filter(Asset.file_format == file_format.lower())
        if commercial is not None:
            q = q.filter(Asset.commercial_use == commercial)
        if favorite is not None:
            q = q.filter(Asset.favorite == favorite)
        if min_triangles is not None:
            q = q.filter(Asset.triangle_count >= min_triangles)
        if max_triangles is not None:
            q = q.filter(Asset.triangle_count <= max_triangles)
        if min_size is not None:
            q = q.filter(Asset.file_size >= min_size)
        if max_size is not None:
            q = q.filter(Asset.file_size <= max_size)
        if tag:
            q = q.join(Tag, Tag.asset_id == Asset.id).filter(Tag.name == tag)
        total = q.count()
        col = getattr(Asset, sort, Asset.created_at)
        q = q.order_by(col.desc() if order == "desc" else col.asc())
        items = q.offset(offset).limit(limit).all()
        return items, total

    # --- files -------------------------------------------------------------
    def add_file(self, asset_id: str, kind: str, path: str, *, size: int = 0,
                 sha256: str | None = None, file_format: str | None = None, version: int = 1) -> AssetFile:
        f = AssetFile(asset_id=asset_id, kind=kind, path=path, size=size,
                      sha256=sha256, file_format=file_format, version=version)
        self.db.add(f)
        self.db.commit()
        self.db.refresh(f)
        return f

    def list_files(self, asset_id: str) -> list[AssetFile]:
        return self.db.query(AssetFile).filter(AssetFile.asset_id == asset_id).all()

    # --- tags --------------------------------------------------------------
    def add_tag(self, asset_id: str, name: str, *, source: str = "manual", confidence: float | None = None) -> Tag:
        existing = (
            self.db.query(Tag).filter(Tag.asset_id == asset_id, Tag.name == name).first()
        )
        if existing:
            return existing
        t = Tag(asset_id=asset_id, name=name, source=source, confidence=confidence)
        self.db.add(t)
        self.db.add(TagHistory(asset_id=asset_id, name=name, action="added", source=source))
        self.db.commit()
        return t

    def remove_tag(self, asset_id: str, name: str) -> bool:
        t = self.db.query(Tag).filter(Tag.asset_id == asset_id, Tag.name == name).first()
        if not t:
            return False
        self.db.delete(t)
        self.db.add(TagHistory(asset_id=asset_id, name=name, action="removed", source="manual"))
        self.db.commit()
        return True

    def list_tags(self, asset_id: str) -> list[Tag]:
        return self.db.query(Tag).filter(Tag.asset_id == asset_id).all()

    def replace_auto_tags(self, asset_id: str, tags: list[str], confidence: float | None = None) -> None:
        # remove previous auto tags, keep manual ones
        self.db.query(Tag).filter(Tag.asset_id == asset_id, Tag.source == "auto").delete()
        for name in tags:
            self.db.add(Tag(asset_id=asset_id, name=name, source="auto", confidence=confidence))
        self.db.commit()

    # --- components / materials / relations -------------------------------
    def clear_analysis_children(self, asset_id: str) -> None:
        for model in (Component, Material, SpatialRelation, Connector):
            self.db.query(model).filter(model.asset_id == asset_id).delete()
        self.db.commit()

    def add_component(self, asset_id: str, **fields) -> Component:
        c = Component(asset_id=asset_id, **fields)
        self.db.add(c)
        return c

    def add_material(self, asset_id: str, **fields) -> Material:
        m = Material(asset_id=asset_id, **fields)
        self.db.add(m)
        return m

    def add_spatial_relation(self, asset_id: str, **fields) -> SpatialRelation:
        r = SpatialRelation(asset_id=asset_id, **fields)
        self.db.add(r)
        return r

    def add_connector(self, asset_id: str, **fields) -> Connector:
        c = Connector(asset_id=asset_id, **fields)
        self.db.add(c)
        return c

    def commit(self) -> None:
        self.db.commit()

    def list_components(self, asset_id: str) -> list[Component]:
        return self.db.query(Component).filter(Component.asset_id == asset_id).order_by(Component.node_id).all()

    def list_materials(self, asset_id: str) -> list[Material]:
        return self.db.query(Material).filter(Material.asset_id == asset_id).order_by(Material.material_index).all()

    def list_spatial(self, asset_id: str) -> list[SpatialRelation]:
        return self.db.query(SpatialRelation).filter(SpatialRelation.asset_id == asset_id).all()

    def list_connectors(self, asset_id: str) -> list[Connector]:
        return self.db.query(Connector).filter(Connector.asset_id == asset_id).all()

    # --- analyses ----------------------------------------------------------
    def add_analysis(self, asset_id: str, **fields) -> AnalysisResult:
        a = AnalysisResult(asset_id=asset_id, **fields)
        self.db.add(a)
        self.db.commit()
        self.db.refresh(a)
        return a

    def latest_analysis(self, asset_id: str) -> AnalysisResult | None:
        return (
            self.db.query(AnalysisResult)
            .filter(AnalysisResult.asset_id == asset_id)
            .order_by(AnalysisResult.created_at.desc())
            .first()
        )

    # --- license -----------------------------------------------------------
    def set_license_record(self, asset_id: str, **fields) -> LicenseRecord:
        rec = self.db.query(LicenseRecord).filter(LicenseRecord.asset_id == asset_id).first()
        if rec is None:
            rec = LicenseRecord(asset_id=asset_id, **fields)
            self.db.add(rec)
        else:
            for k, v in fields.items():
                setattr(rec, k, v)
        self.db.commit()
        self.db.refresh(rec)
        return rec

    def get_license_record(self, asset_id: str) -> LicenseRecord | None:
        return self.db.query(LicenseRecord).filter(LicenseRecord.asset_id == asset_id).first()

    def add_license_history(self, asset_id: str, *, field: str, old_value, new_value,
                            changed_by: str = "system", note: str | None = None) -> LicenseHistory:
        h = LicenseHistory(asset_id=asset_id, field=field, old_value=str(old_value),
                           new_value=str(new_value), changed_by=changed_by, note=note)
        self.db.add(h)
        self.db.commit()
        return h

    def list_license_history(self, asset_id: str) -> list[LicenseHistory]:
        return (
            self.db.query(LicenseHistory)
            .filter(LicenseHistory.asset_id == asset_id)
            .order_by(LicenseHistory.changed_at.desc())
            .all()
        )

    # --- statistics --------------------------------------------------------
    def stats(self) -> dict:
        total = self.db.query(func.count(Asset.id)).scalar() or 0
        commercial = self.db.query(func.count(Asset.id)).filter(Asset.commercial_use.is_(True)).scalar() or 0
        non_commercial = self.db.query(func.count(Asset.id)).filter(Asset.license_group == "B").scalar() or 0
        unknown_license = self.db.query(func.count(Asset.id)).filter(Asset.license_group.in_(["D", "E"])).scalar() or 0
        pending = self.db.query(func.count(Asset.id)).filter(Asset.status.in_(["imported", "queued", "analyzing"])).scalar() or 0
        failed = self.db.query(func.count(Asset.id)).filter(Asset.status == "failed").scalar() or 0
        total_storage = self.db.query(func.coalesce(func.sum(Asset.file_size), 0)).scalar() or 0
        by_category = dict(
            self.db.query(Asset.category, func.count(Asset.id)).group_by(Asset.category).all()
        )
        by_provider = dict(
            self.db.query(Asset.source_provider, func.count(Asset.id)).group_by(Asset.source_provider).all()
        )
        by_group = dict(
            self.db.query(Asset.license_group, func.count(Asset.id)).group_by(Asset.license_group).all()
        )
        recent = (
            self.db.query(Asset).order_by(Asset.created_at.desc()).limit(8).all()
        )
        return {
            "total_assets": total,
            "commercial_assets": commercial,
            "non_commercial_assets": non_commercial,
            "unknown_license_assets": unknown_license,
            "pending_analysis": pending,
            "analysis_failed": failed,
            "total_storage_bytes": int(total_storage),
            "assets_by_category": by_category,
            "assets_by_provider": by_provider,
            "assets_by_license_group": by_group,
            "recent_imports": [
                {"id": a.id, "name": a.name, "status": a.status,
                 "category": a.category, "created_at": a.created_at.isoformat() if a.created_at else None}
                for a in recent
            ],
        }
