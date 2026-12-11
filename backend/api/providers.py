"""Provider API routes."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.schemas.api import ProviderOut
from backend.services.discovery_service import DiscoveryService

router = APIRouter(prefix="/api/providers", tags=["providers"])
_service = DiscoveryService()


@router.get("", response_model=list[ProviderOut])
def list_providers():
    return [ProviderOut(provider_id=p["provider_id"], name=p["name"], enabled=True, status=None)
            for p in _service.provider_infos()]


@router.get("/{provider_id}/health")
def provider_health(provider_id: str):
    try:
        return {"provider_id": provider_id, **_service.health(provider_id)}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(404, f"provider {provider_id} unavailable: {exc}")
