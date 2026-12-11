"""Discovery service: search providers, verify licenses, apply collection policy."""
from __future__ import annotations

from sqlalchemy.orm import Session

from backend.licenses import classifier
from backend.providers import registry
from backend.providers.base import AssetMetadata, ResourceProvider
from backend.repositories.asset_repository import AssetRepository
from backend.repositories.task_repository import TaskRepository


class DiscoveryError(Exception):
    pass


def _decision(meta: AssetMetadata) -> tuple[str, str]:
    """Return (action, reason). action in {auto_import, manual_review, blocked}."""
    li = meta.license
    if li is None:
        return "manual_review", "license_missing"
    definition = classifier.classify(li.name, spdx_hint=li.spdx_id)
    provider_allows = li.download_permission == "allowed"
    if definition.group == "E":
        return "blocked", "license_forbids_collection"
    if definition.group == "D" or li.download_permission == "unknown":
        return "manual_review", "license_unknown_needs_review"
    if definition.group == "C":
        return "manual_review", "special_license_conditions"
    if classifier.can_auto_download(definition, provider_allows_download=provider_allows):
        return "auto_import", "license_commercial_ok"
    return "manual_review", "provider_download_not_allowed"


class DiscoveryService:
    def _provider(self, provider_id: str) -> ResourceProvider:
        p = registry.get(provider_id)
        if p is None:
            raise DiscoveryError(f"unknown provider {provider_id!r}")
        return p

    def provider_infos(self) -> list[dict]:
        out = []
        for p in registry.all_providers():
            out.append({"provider_id": p.provider_id, "name": p.provider_name()})
        return out

    def health(self, provider_id: str) -> dict:
        return self._provider(provider_id).health_check()

    def search(self, provider_id: str, query: str, filters: dict | None = None) -> list[dict]:
        provider = self._provider(provider_id)
        metas = provider.search_assets(query, filters or {})
        results = []
        for m in metas:
            definition = classifier.classify(
                m.license.name if m.license else None,
                spdx_hint=m.license.spdx_id if m.license else None,
            )
            action, reason = _decision(m)
            results.append({
                "external_id": m.external_id,
                "name": m.name,
                "provider": m.provider,
                "source_url": m.source_url,
                "author": m.author,
                "categories": m.categories,
                "tags": m.tags,
                "thumbnail_url": m.thumbnail_url,
                "download_count": m.download_count,
                "license": {
                    "name": m.license.name if m.license else "Unknown",
                    "spdx_id": m.license.spdx_id if m.license else None,
                    "group": definition.group,
                    "commercial_use": definition.commercial_use,
                    "attribution_required": definition.attribution_required,
                    "download_permission": m.license.download_permission if m.license else "unknown",
                },
                "decision": action,
                "decision_reason": reason,
                "can_auto_import": action == "auto_import",
            })
        return results

    def get_metadata(self, provider_id: str, external_id: str) -> dict:
        provider = self._provider(provider_id)
        m = provider.get_asset_metadata(external_id)
        definition = classifier.classify(m.license.name if m.license else None,
                                         spdx_hint=m.license.spdx_id if m.license else None)
        action, reason = _decision(m)
        return {
            "external_id": m.external_id, "name": m.name, "provider": m.provider,
            "source_url": m.source_url, "author": m.author, "categories": m.categories,
            "tags": m.tags, "thumbnail_url": m.thumbnail_url, "download_count": m.download_count,
            "dimensions": m.dimensions, "polycount": m.polycount,
            "license": {"name": m.license.name if m.license else "Unknown",
                        "spdx_id": m.license.spdx_id if m.license else None,
                        "group": definition.group, "commercial_use": definition.commercial_use,
                        "attribution_required": definition.attribution_required,
                        "download_permission": m.license.download_permission if m.license else "unknown"},
            "decision": action, "decision_reason": reason,
        }

    def import_candidate(self, db: Session, provider_id: str, external_id: str) -> dict:
        """Apply policy and either enqueue an import task or flag manual review.

        De-duplicates repeated clicks: if the asset is already imported, or a
        task for it is already active, returns that instead of creating a new
        task. The returned dict always carries a human ``name`` so the UI can
        show which asset a task belongs to.
        """
        provider = self._provider(provider_id)
        meta = provider.get_asset_metadata(external_id)
        action, reason = _decision(meta)
        if action == "blocked":
            return {"action": "blocked", "reason": reason, "external_id": external_id,
                    "name": meta.name}
        if action == "manual_review":
            return {"action": "manual_review", "reason": reason, "external_id": external_id,
                    "name": meta.name,
                    "message": "License/download needs human review before import."}

        # already imported?
        existing_asset = AssetRepository(db).get_by_external(provider_id, external_id)
        if existing_asset is not None:
            return {"action": "already_imported", "reason": "asset_exists",
                    "external_id": external_id, "name": meta.name,
                    "asset_id": existing_asset.id, "status": existing_asset.status}

        # already queued/running?
        active = TaskRepository(db).find_active_import(provider_id, external_id)
        if active is not None:
            return {"action": "already_queued", "reason": "task_active",
                    "external_id": external_id, "name": meta.name,
                    "task_id": active.id, "status": active.status}

        # auto import -> enqueue background task
        from backend.tasks.queue import enqueue_asset_import
        task = enqueue_asset_import(db, provider_id, external_id, name=meta.name)
        return {"action": "auto_import", "reason": reason, "external_id": external_id,
                "name": meta.name, "task_id": task.id, "status": task.status}
