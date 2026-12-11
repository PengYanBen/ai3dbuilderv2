"""Poly Haven provider — official API at https://api.polyhaven.com.

Endpoints verified live (2026-12):
  GET /assets?t=models            -> {asset_id: {name, categories, tags, download_count, ...}}
  GET /info/{id}                  -> full metadata (name, authors{}, categories, tags, thumbnail_url, dimensions, polycount)
  GET /files/{id}                 -> {format: {resolution: {"gltf": {"url": ...}}}}
Poly Haven assets are CC0.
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

BASE = "https://api.polyhaven.com"
ALLOWED_HOSTS = {"api.polyhaven.com", "dl.polyhaven.org", "cdn.polyhaven.com"}
LICENSE = LicenseInfo(
    name="CC0 1.0 Universal",
    spdx_id="CC0-1.0",
    url="https://creativecommons.org/publicdomain/zero/1.0/",
    commercial_use=True,
    download_permission="allowed",
    evidence="Poly Haven publishes all assets under CC0 (see https://polyhaven.com/license).",
)


class PolyHavenProvider(ResourceProvider):
    provider_id = "polyhaven"

    def provider_name(self) -> str:
        return "Poly Haven"

    def _get(self, path: str) -> dict:
        url = BASE + path
        req = urllib.request.Request(url, headers={"User-Agent": "ai3d-asset-lib/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except Exception as exc:  # noqa: BLE001
            raise ProviderUnavailable(f"PolyHaven API error: {exc}") from exc

    def health_check(self) -> dict:
        try:
            data = self._get("/assets?type=models")
            return {"status": "ok", "asset_count": len(data)}
        except Exception as exc:  # noqa: BLE001
            return {"status": "unavailable", "error": str(exc)}

    def _to_meta(self, aid: str, info: dict) -> AssetMetadata:
        authors = info.get("authors") or {}
        author = ", ".join(authors.keys()) if authors else None
        return AssetMetadata(
            external_id=aid,
            name=info.get("name", aid),
            provider=self.provider_id,
            source_url=f"https://polyhaven.com/a/{aid}",
            author=author,
            categories=info.get("categories", []) or [],
            tags=info.get("tags", []) or [],
            thumbnail_url=info.get("thumbnail_url"),
            download_count=info.get("download_count"),
            dimensions=info.get("dimensions"),
            polycount=info.get("polycount"),
            license=LICENSE,
            raw=info,
        )

    def search_assets(self, query: str, filters: dict | None = None) -> list[AssetMetadata]:
        filters = filters or {}
        listing = self._get("/assets?type=models")
        q = (query or "").lower().strip()
        limit = int(filters.get("limit", 50))
        out: list[AssetMetadata] = []
        for aid, row in listing.items():
            hay = " ".join([row.get("name", "")] + (row.get("tags") or []) + (row.get("categories") or [])).lower()
            if q and q not in hay:
                continue
            out.append(AssetMetadata(
                external_id=aid, name=row.get("name", aid), provider=self.provider_id,
                source_url=f"https://polyhaven.com/a/{aid}",
                categories=row.get("categories", []) or [], tags=row.get("tags", []) or [],
                thumbnail_url=row.get("thumbnail_url"),
                download_count=row.get("download_count"), license=LICENSE, raw=row,
            ))
            if len(out) >= limit:
                break
        return out

    def get_asset_metadata(self, external_id: str) -> AssetMetadata:
        return self._to_meta(external_id, self._get(f"/info/{external_id}"))

    def get_license(self, external_id: str) -> LicenseInfo:
        return LICENSE

    def get_download_options(self, external_id: str) -> list[DownloadOption]:
        files = self._get(f"/files/{external_id}")
        options: list[DownloadOption] = []
        # prefer gltf (web-loadable), lowest resolution first for size
        for fmt in ("gltf", "fbx"):
            node = files.get(fmt)
            if not isinstance(node, dict):
                continue
            for res in ("1k", "2k", "4k"):
                entry = node.get(res)
                if isinstance(entry, dict) and fmt in entry and isinstance(entry[fmt], dict):
                    main = entry[fmt]
                    url = main.get("url")
                    includes = []
                    inc = main.get("include") or {}
                    if isinstance(inc, dict):
                        for fname, fmeta in inc.items():
                            if isinstance(fmeta, dict) and fmeta.get("url"):
                                includes.append(fmeta["url"])
                    if url:
                        options.append(DownloadOption(format=fmt, url=url, includes=includes,
                                                       note=f"resolution={res}"))
                        break
            if options:
                break
        return options

    def download_asset(self, external_id: str, destination: str) -> str:
        options = self.get_download_options(external_id)
        if not options:
            raise ProviderError(f"no downloadable glTF/FBX option for {external_id}")
        opt = options[0]
        os.makedirs(destination, exist_ok=True)
        main_name = os.path.basename(urllib.parse.urlparse(opt.url).path)
        main_path = os.path.join(destination, main_name)
        safe_download(opt.url, main_path, allowed_hosts=ALLOWED_HOSTS)
        # download include files (textures/bin) preserving relative names
        for inc_url in opt.includes:
            inc_name = os.path.basename(urllib.parse.urlparse(inc_url).path)
            safe_download(inc_url, os.path.join(destination, inc_name), allowed_hosts=ALLOWED_HOSTS)
        return main_path
