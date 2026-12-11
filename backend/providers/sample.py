"""Sample provider — offline, local-only source.

Serves the bundled fixture models so the full discovery -> download -> analysis
-> manifest pipeline can be demonstrated and tested WITHOUT any network
access. It does not pretend to be a real website; its assets are local test
fixtures, and it is clearly labelled as an offline sample source.
"""
from __future__ import annotations

import os
import shutil

from backend.config import BASE_DIR
from backend.providers.base import (
    AssetMetadata,
    DownloadOption,
    LicenseInfo,
    ProviderError,
    ResourceProvider,
)

FIXTURE_DIR = BASE_DIR / "tests" / "fixtures" / "models"

# Fixture licence map; default CC-BY-4.0 so attribution paths get exercised too.
_FIXTURE_LICENSES = {
    "cube": LicenseInfo("CC0 1.0 Universal", "CC0-1.0",
                        "https://creativecommons.org/publicdomain/zero/1.0/", True, "allowed", "local fixture"),
    "building_multi": LicenseInfo("CC BY 4.0", "CC-BY-4.0",
                                  "https://creativecommons.org/licenses/by/4.0/", True, "allowed", "local fixture"),
    "multi_island": LicenseInfo("CC BY-NC 4.0", "CC-BY-NC-4.0",
                                "https://creativecommons.org/licenses/by-nc/4.0/", False, "allowed", "local fixture"),
    "open_mesh": LicenseInfo("Unknown", None, None, None, "unknown", "local fixture"),
}


class SampleProvider(ResourceProvider):
    provider_id = "sample"

    def provider_name(self) -> str:
        return "Local Sample (offline)"

    def _fixtures(self) -> dict[str, str]:
        if not FIXTURE_DIR.exists():
            return {}
        out = {}
        for fn in os.listdir(FIXTURE_DIR):
            stem, ext = os.path.splitext(fn)
            if ext.lower().lstrip(".") in ("glb", "gltf", "obj", "stl", "ply"):
                out[stem] = os.path.join(FIXTURE_DIR, fn)
        return out

    def health_check(self) -> dict:
        return {"status": "ok", "asset_count": len(self._fixtures())}

    def _meta(self, stem: str) -> AssetMetadata:
        lic = _FIXTURE_LICENSES.get(stem, LicenseInfo("Unknown", None, None, None, "unknown", "local fixture"))
        return AssetMetadata(
            external_id=stem, name=stem.replace("_", " ").title(), provider=self.provider_id,
            source_url=f"file://{FIXTURE_DIR}/{stem}", author="AI3D fixtures",
            tags=[stem.split("_")[0]], license=lic, raw={"fixture": stem},
        )

    def search_assets(self, query: str, filters: dict | None = None) -> list[AssetMetadata]:
        q = (query or "").lower().strip()
        out = []
        for stem in self._fixtures():
            if not q or q in stem.lower() or q in stem.replace("_", " ").lower():
                out.append(self._meta(stem))
        return out

    def get_asset_metadata(self, external_id: str) -> AssetMetadata:
        if external_id not in self._fixtures():
            raise ProviderError(f"fixture {external_id} not found")
        return self._meta(external_id)

    def get_license(self, external_id: str) -> LicenseInfo:
        return _FIXTURE_LICENSES.get(
            external_id, LicenseInfo("Unknown", None, None, None, "unknown", "local fixture")
        )

    def get_download_options(self, external_id: str) -> list[DownloadOption]:
        files = self._fixtures()
        if external_id not in files:
            raise ProviderError(f"fixture {external_id} not found")
        path = files[external_id]
        return [DownloadOption(format=os.path.splitext(path)[1].lstrip("."),
                               url=f"file://{path}", size_bytes=os.path.getsize(path))]

    def download_asset(self, external_id: str, destination: str) -> str:
        files = self._fixtures()
        if external_id not in files:
            raise ProviderError(f"fixture {external_id} not found")
        os.makedirs(destination, exist_ok=True)
        dest = os.path.join(destination, os.path.basename(files[external_id]))
        shutil.copy2(files[external_id], dest)
        return dest
