"""Provider registry (plugin discovery)."""
from __future__ import annotations

from backend.providers.base import ResourceProvider

_REGISTRY: dict[str, ResourceProvider] = {}


def register(provider: ResourceProvider) -> None:
    _REGISTRY[provider.provider_id] = provider


def get(provider_id: str) -> ResourceProvider | None:
    return _REGISTRY.get(provider_id)


def all_providers() -> list[ResourceProvider]:
    return list(_REGISTRY.values())


def _bootstrap() -> None:
    from backend.config import get_settings
    from backend.providers.sample import SampleProvider

    s = get_settings()
    # Always register the offline sample provider so the pipeline is
    # demonstrable without network access.
    register(SampleProvider())

    if s.polyhaven_enabled:
        try:
            from backend.providers.polyhaven import PolyHavenProvider
            register(PolyHavenProvider())
        except Exception:  # noqa: BLE001
            pass
    if s.ambientcg_enabled:
        try:
            from backend.providers.ambientcg import AmbientCGProvider
            register(AmbientCGProvider())
        except Exception:  # noqa: BLE001
            pass
    if s.polypizza_enabled:
        try:
            from backend.providers.polypizza import PolyPizzaProvider
            register(PolyPizzaProvider())
        except Exception:  # noqa: BLE001
            pass


_bootstrap()
