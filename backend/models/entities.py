"""SQLAlchemy ORM entities.

Design notes
------------
* Large geometry payloads (vertices, point clouds) are NOT stored in the DB.
  The DB stores summaries plus a *path* to the versioned JSON/NPZ/GLB files
  produced by the analysis pipeline (see ``backend/analysis``).
* JSON columns keep flexible, schema-versioned analysis blobs queryable
  without a rigid relational model, while core relational facts (license,
  hashes, status) stay in typed columns for filtering.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Provider(Base):
    __tablename__ = "providers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # e.g. "polyhaven"
    display_name: Mapped[str] = mapped_column(String(128))
    homepage: Mapped[str | None] = mapped_column(String(512), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(512), index=True)
    original_filename: Mapped[str | None] = mapped_column(String(512), nullable=True)
    file_format: Mapped[str] = mapped_column(String(16), index=True)  # glb/gltf/obj/fbx/stl...
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    file_hash_sha256: Mapped[str | None] = mapped_column(String(64), index=True)

    # provenance
    source_provider: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    source_external_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    author: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # license snapshot (authoritative detail lives in LicenseRecord)
    license_spdx: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    license_group: Mapped[str | None] = mapped_column(String(2), index=True, nullable=True)  # A..E
    commercial_use: Mapped[bool | None] = mapped_column(Boolean, index=True, nullable=True)

    # classification / display
    category: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    sub_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    thumbnail_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    preview_glb_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    manifest_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    unit: Mapped[str | None] = mapped_column(String(16), nullable=True)
    coordinate_system: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # lifecycle
    status: Mapped[str] = mapped_column(String(24), default="imported", index=True)
    # imported -> queued -> analyzing -> analyzed | failed
    triangle_count: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    favorite: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, onupdate=_utcnow)

    files: Mapped[list["AssetFile"]] = relationship(back_populates="asset", cascade="all, delete-orphan")
    license_record: Mapped["LicenseRecord | None"] = relationship(
        back_populates="asset", cascade="all, delete-orphan", uselist=False
    )
    tags: Mapped[list["Tag"]] = relationship(back_populates="asset", cascade="all, delete-orphan")
    components: Mapped[list["Component"]] = relationship(back_populates="asset", cascade="all, delete-orphan")
    materials: Mapped[list["Material"]] = relationship(back_populates="asset", cascade="all, delete-orphan")
    analyses: Mapped[list["AnalysisResult"]] = relationship(back_populates="asset", cascade="all, delete-orphan")


class AssetFile(Base):
    __tablename__ = "asset_files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(24))  # source|normalized|preview|thumbnail|analysis|texture
    path: Mapped[str] = mapped_column(String(1024))
    size: Mapped[int] = mapped_column(Integer, default=0)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    file_format: Mapped[str | None] = mapped_column(String(16), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    asset: Mapped["Asset"] = relationship(back_populates="files")


class LicenseRecord(Base):
    """Per-asset license snapshot with evidence + verification state."""

    __tablename__ = "license_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), unique=True, index=True)

    license_name: Mapped[str] = mapped_column(String(256))
    spdx_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    license_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    commercial_use: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    non_commercial_restriction: Mapped[bool] = mapped_column(Boolean, default=False)
    attribution_required: Mapped[bool] = mapped_column(Boolean, default=False)
    modification_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    redistribution_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    share_alike_required: Mapped[bool] = mapped_column(Boolean, default=False)

    group: Mapped[str] = mapped_column(String(2))  # A..E
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    author: Mapped[str | None] = mapped_column(String(512), nullable=True)
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    download_permission: Mapped[str] = mapped_column(String(32), default="unknown")  # allowed|denied|unknown

    license_evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(24), default="unknown")  # verified|unverified|unknown
    verification_timestamp: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    asset: Mapped["Asset"] = relationship(back_populates="license_record")


class LicenseHistory(Base):
    __tablename__ = "license_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    field: Mapped[str] = mapped_column(String(64))
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by: Mapped[str] = mapped_column(String(64), default="system")
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (UniqueConstraint("asset_id", "name", name="uq_tag_asset_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    source: Mapped[str] = mapped_column(String(16), default="auto")  # auto|manual
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    asset: Mapped["Asset"] = relationship(back_populates="tags")


class TagHistory(Base):
    __tablename__ = "tag_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(128))
    action: Mapped[str] = mapped_column(String(16))  # added|removed
    source: Mapped[str] = mapped_column(String(16), default="manual")
    changed_by: Mapped[str] = mapped_column(String(64), default="system")
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Component(Base):
    __tablename__ = "components"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    node_id: Mapped[int] = mapped_column(Integer)  # stable index within asset
    object_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    mesh_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    component_type: Mapped[str | None] = mapped_column(String(64), nullable=True)

    bbox: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    position: Mapped[list | None] = mapped_column(JSON, nullable=True)
    rotation: Mapped[list | None] = mapped_column(JSON, nullable=True)
    scale: Mapped[list | None] = mapped_column(JSON, nullable=True)
    dimensions: Mapped[list | None] = mapped_column(JSON, nullable=True)

    vertex_count: Mapped[int] = mapped_column(Integer, default=0)
    triangle_count: Mapped[int] = mapped_column(Integer, default=0)
    material_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    connected_component_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    parent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    child_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)

    semantic_role: Mapped[str] = mapped_column(String(64), default="UNKNOWN")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)

    asset: Mapped["Asset"] = relationship(back_populates="components")


class SpatialRelation(Base):
    __tablename__ = "spatial_relations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    source_component_id: Mapped[str] = mapped_column(String(36))
    target_component_id: Mapped[str] = mapped_column(String(36))
    relationship_type: Mapped[str] = mapped_column(String(32))
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)


class Connector(Base):
    __tablename__ = "connectors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    component_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    connection_position: Mapped[list | None] = mapped_column(JSON, nullable=True)
    connection_direction: Mapped[list | None] = mapped_column(JSON, nullable=True)
    connection_normal: Mapped[list | None] = mapped_column(JSON, nullable=True)
    connection_width: Mapped[float | None] = mapped_column(Float, nullable=True)
    connection_height: Mapped[float | None] = mapped_column(Float, nullable=True)
    connection_shape: Mapped[str | None] = mapped_column(String(32), nullable=True)
    connection_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    compatible_component_types: Mapped[list | None] = mapped_column(JSON, nullable=True)
    rotation_constraints: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    tolerance: Mapped[float | None] = mapped_column(Float, nullable=True)
    detected_by: Mapped[str] = mapped_column(String(32), default="rule")  # rule|manual
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    material_index: Mapped[int] = mapped_column(Integer, default=0)
    name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    base_color: Mapped[list | None] = mapped_column(JSON, nullable=True)
    metallic: Mapped[float | None] = mapped_column(Float, nullable=True)
    roughness: Mapped[float | None] = mapped_column(Float, nullable=True)
    alpha_mode: Mapped[str | None] = mapped_column(String(16), nullable=True)
    normal_map: Mapped[str | None] = mapped_column(String(512), nullable=True)
    texture_maps: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    texture_resolution: Mapped[str | None] = mapped_column(String(32), nullable=True)
    uv_layers: Mapped[list | None] = mapped_column(JSON, nullable=True)
    uv_islands: Mapped[int | None] = mapped_column(Integer, nullable=True)

    asset: Mapped["Asset"] = relationship(back_populates="materials")


class AnalysisResult(Base):
    """A versioned analysis run; the heavy payload lives on disk."""

    __tablename__ = "analysis_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(32), default="full")  # full|geometry|topology...
    file_hash_sha256: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    engine_version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    algorithm_versions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    detail_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    asset: Mapped["Asset"] = relationship(back_populates="analyses")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    type: Mapped[str] = mapped_column(String(48), index=True)
    # discovery|download|license_verification|model_inspection|geometry_analysis|
    # semantic_classification|thumbnail_generation|glb_conversion|asset_import
    status: Mapped[str] = mapped_column(String(16), default="queued", index=True)
    # queued|running|succeeded|failed|retrying|canceled
    progress: Mapped[int] = mapped_column(Integer, default=0)  # 0..100
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    logs: Mapped[str | None] = mapped_column(Text, nullable=True)
    asset_id: Mapped[str | None] = mapped_column(String(36), index=True, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
