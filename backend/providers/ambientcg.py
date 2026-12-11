"""ambientCG provider — official API at https://ambientcg.com/api/v2.

Verified live (2026-12):
  GET /full_json?type=3DModel&limit=100&include=downloadData&q=<kw>
    -> {searchQuery, numberOfResults, foundAssets:[{assetId, displayName, tags,
        downloadFolders:{default:{downloadFiletypeCategories:{zip:{downloads:[{fullDownloadPath, downloadLink}]}}}},
        previewImage:{...}, ...}]}
ambientCG assets are published under CC0.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request

from backend.providers.base import (
    AssetMetadata,
    DownloadOption,
    LicenseInfo,
    ProviderError,
    ProviderUnavailable,
    ResourceProvider,
    safe_download,
)

BASE = "https://ambientcg.com/api/v2"
LICENSE = LicenseInfo(
    name="CC0 1.0 Universal",
    spdx_id="CC0-1.0",
    url="https://ambientcg.com/license",
    commercial_use=True,
    download_permission="allowed",
    evidence="ambientCG publishes assets under CC0 (https://ambientcg.com/license).",
)


class AmbientCGProvider(ResourceProvider):
    provider_id = "ambientcg"

    def provider_name(self) -> str:
        return "ambientCG"

    def _get(self, path: str) -> dict:
        req = urllib.request.Request(BASE + path, headers={"User-Agent": "ai3d-asset-lib/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except Exception as exc:  # noqa: BLE001
            raise ProviderUnavailable(f"ambientCG API error: {exc}") from exc

    def health_check(self) -> dict:
        try:
            data = self._get("/full_json?type=3d-model&limit=1")
            return {"status": "ok", "numberOfResults": data.get("numberOfResults")}
        except Exception as exc:  # noqa: BLE001
            return {"status": "unavailable", "error": str(exc)}

    def _to_meta(self, a: dict) -> AssetMetadata:
        return AssetMetadata(
            external_id=a.get("assetId"),
            name=a.get("displayName") or a.get("assetId"),
            provider=self.provider_id,
            source_url=f"https://ambientcg.com/view?id={a.get('assetId')}",
            author="ambientCG",
            categories=[a.get("category")] if a.get("category") else [],
            tags=a.get("tags", []) or [],
            thumbnail_url=(a.get("previewImage") or {}).get("256-PNG") or (a.get("previewImage") or {}).get("128-PNG"),
            download_count=a.get("downloadCount"),
            license=LICENSE,
            raw=a,
        )

    def search_assets(self, query: str, filters: dict | None = None) -> list[AssetMetadata]:
        filters = filters or {}
        limit = int(filters.get("limit", 50))
        q = urllib.parse.quote(query or "")
        data = self._get(f"/full_json?type=3d-model&limit={limit}&include=downloadData&q={q}")
        out = []
        for a in data.get("foundAssets", []):
            # only keep actual 3D models (API can return materials too)
            if (a.get("dataType") or "").lower() in ("3dmodel", "3d-model", "model"):
                out.append(self._to_meta(a))
        return out

    def get_asset_metadata(self, external_id: str) -> AssetMetadata:
        # fetch by stable id (works for any asset type); ambientCG ignores type=3DModel
        data = self._get(f"/full_json?id={urllib.parse.quote(external_id)}&limit=50&include=downloadData")
        for a in data.get("foundAssets", []):
            if a.get("assetId", "").lower() == external_id.lower():
                return self._to_meta(a)
        raise ProviderError(f"asset {external_id} not found on ambientCG")

    def get_license(self, external_id: str) -> LicenseInfo:
        return LICENSE

    def get_download_options(self, external_id: str) -> list[DownloadOption]:
        meta = self.get_asset_metadata(external_id)
        folders = (meta.raw or {}).get("downloadFolders", {})
        options: list[DownloadOption] = []
        for _fname, folder in folders.items():
            cats = (folder or {}).get("downloadFiletypeCategories", {})
            for _cat, catt in cats.items():
                for dl in (catt or {}).get("downloads", []):
                    path = dl.get("fullDownloadPath") or dl.get("downloadLink")
                    if path:
                        options.append(DownloadOption(format="zip", url=path,
                                                       note=f"{_fname}/{_cat}"))
        return options

    def download_asset(self, external_id: str, destination: str) -> str:
        options = self.get_download_options(external_id)
        if not options:
            raise ProviderError(f"no download option for {external_id}")
        opt = options[0]
        os.makedirs(destination, exist_ok=True)
        zip_path = os.path.join(destination, os.path.basename(urllib.parse.urlparse(opt.url).path) or f"{external_id}.zip")
        # ambientCG may redirect to a CDN host, so rely on the SSRF private-IP guard
        safe_download(opt.url, zip_path, allowed_hosts=None)
        return zip_path
