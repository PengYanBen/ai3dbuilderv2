"""Pydantic API schemas (request/response models with OpenAPI docs)."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class LicenseOut(BaseModel):
    license_name: str
    spdx_id: str | None = None
    license_url: str | None = None
    group: str
    commercial_use: bool | None = None
    non_commercial_restriction: bool = False
    attribution_required: bool = False
    modification_allowed: bool | None = None
    redistribution_allowed: bool | None = None
    share_alike_required: bool = False
    source_url: str | None = None
    author: str | None = None
    provider: str | None = None
    download_permission: str = "unknown"
    license_evidence: str | None = None
    verification_status: str = "unknown"
    verification_timestamp: datetime | None = None

    model_config = {"from_attributes": True}


class AssetSummary(BaseModel):
    id: str
    name: str
    category: str | None = None
    sub_category: str | None = None
    file_format: str
    file_size: int = 0
    triangle_count: int | None = None
    source_provider: str | None = None
    license_spdx: str | None = None
    license_group: str | None = None
    commercial_use: bool | None = None
    status: str
    favorite: bool = False
    thumbnail_url: str | None = None
    created_at: datetime | None = None


class ComponentOut(BaseModel):
    component_id: str
    node_id: int
    object_name: str | None = None
    semantic_role: str = "UNKNOWN"
    confidence: float = 0.0
    bounding_box: dict | None = None
    position: list | None = None
    dimensions: list | None = None
    vertex_count: int = 0
    triangle_count: int = 0
    material_ids: list | None = None


class TagOut(BaseModel):
    name: str
    source: str
    confidence: float | None = None


class AssetDetail(BaseModel):
    id: str
    name: str
    original_filename: str | None = None
    file_format: str
    file_size: int
    file_hash_sha256: str | None = None
    source_provider: str | None = None
    source_url: str | None = None
    author: str | None = None
    category: str | None = None
    sub_category: str | None = None
    status: str
    favorite: bool = False
    unit: str | None = None
    coordinate_system: str | None = None
    triangle_count: int | None = None
    license: LicenseOut | None = None
    tags: list[TagOut] = Field(default_factory=list)
    components: list[ComponentOut] = Field(default_factory=list)
    thumbnail_url: str | None = None
    preview_glb_url: str | None = None
    manifest_url: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AssetListResponse(BaseModel):
    items: list[AssetSummary]
    total: int
    offset: int
    limit: int


class TagPatch(BaseModel):
    add: list[str] = Field(default_factory=list)
    remove: list[str] = Field(default_factory=list)


class LicensePatch(BaseModel):
    license_name: str | None = None
    spdx_id: str | None = None
    commercial_use: bool | None = None
    verification_status: str | None = None
    license_evidence: str | None = None
    note: str | None = None
    changed_by: str = "user"


class TaskOut(BaseModel):
    id: str
    type: str
    status: str
    progress: int
    attempts: int
    max_attempts: int
    error: str | None = None
    payload: dict | None = None
    result: dict | None = None
    asset_id: str | None = None
    created_at: datetime | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    items: list[TaskOut]
    total: int


class ProviderOut(BaseModel):
    provider_id: str
    name: str
    enabled: bool = True
    status: str | None = None


class DiscoverySearchRequest(BaseModel):
    provider_id: str
    query: str = ""
    filters: dict[str, Any] | None = None


class DiscoveryImportRequest(BaseModel):
    provider_id: str
    external_id: str


class ImportResponse(BaseModel):
    action: str
    external_id: str
    reason: str | None = None
    task_id: str | None = None
    status: str | None = None
    name: str | None = None
    message: str | None = None
