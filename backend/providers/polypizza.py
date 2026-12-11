"""Poly Pizza provider — 6000+ free low-poly 3D models (CC0 / CC-BY).

Access verified live (2026-12) against the public website JSON endpoints
(no API key required for these):
  GET https://poly.pizza/api/search/<query>   -> {"results":[{id,title,alt,creator{username},
                                                    url,previewUrl,publicID,licence}, ...], count}
  GET https://poly.pizza/api/featured         -> {"featured":[...], "newest":[...], ...}
Model page (GET https://poly.pizza/m/<publicID>) embeds the GLB:
  https://static.poly.pizza/<uuid>.glb
Poly Pizza aggregates CC0 (e.g. Quaternius) and CC-BY (e.g. Google Poly) models;
the per-model ``licence`` field is forwarded to our classifier — we never assume.
"""
from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request

from backend.licenses.classifier import classify
from backend.providers.base import (
    AssetMetadata,
    DownloadOption,
    LicenseInfo,
    ProviderError,
    ProviderUnavailable,
    ResourceProvider,
    safe_download,
)

BASE = "https://poly.pizza"
ALLOWED_HOSTS = {"poly.pizza", "static.poly.pizza"}

_GLB_RE = re.compile(r"https://static\.poly\.pizza/[a-f0-9\-]+\.glb")
_PREVIEW_RE = re.compile(r"https://static\.poly\.pizza/[a-f0-9\-]+\.(?:jpg|jpeg|png|webp)")
_LICENCE_RE = re.compile(r"CC0(?:\s*1\.0)?|CC[-\s]BY(?:[-\s](?:SA|NC|ND))?(?:\s*\d\.\d)?")
_TITLE_RE = re.compile(r'property="og:title"\s+content="([^"]+)"|<title>([^<]*)</title>', re.I)
_USER_RE = re.compile(r'"Username":"([^"]+)"')


def _lic(licence_str: str | None) -> LicenseInfo:
    d = classify(licence_str)
    return LicenseInfo(
        name=licence_str or d.name,
        spdx_id=d.spdx_id,
        url=d.url,
        commercial_use=d.commercial_use,
        download_permission="allowed",
        evidence=f"Poly Pizza per-model licence: {licence_str}" if licence_str else None,
    )


class PolyPizzaProvider(ResourceProvider):
    provider_id = "polypizza"

    def provider_name(self) -> str:
        return "Poly Pizza"

    # --- http helpers ------------------------------------------------------
    def _get(self, url: str) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": "ai3d-asset-lib/1.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read().decode("utf-8", "replace")

    def _get_json(self, url: str) -> dict:
        try:
            return json.loads(self._get(url))
        except Exception as exc:  # noqa: BLE001
            raise ProviderUnavailable(f"Poly Pizza API error: {exc}") from exc

    # --- mapping -----------------------------------------------------------
    def _meta_from_item(self, it: dict) -> AssetMetadata:
        creator = (it.get("creator") or {}).get("username")
        return AssetMetadata(
            external_id=it["publicID"],
            name=it.get("title") or it.get("alt") or it["publicID"],
            provider=self.provider_id,
            source_url=f"{BASE}/m/{it['publicID']}",
            author=creator,
            tags=[],
            thumbnail_url=it.get("previewUrl"),
            license=_lic(it.get("licence")),
            raw=it,
        )

    def _parse_model_page(self, html: str) -> dict:
        glb = _GLB_RE.search(html)
        prev = _PREVIEW_RE.search(html)
        lic = _LICENCE_RE.search(html)
        title = _TITLE_RE.search(html)
        user = _USER_RE.search(html)
        name = None
        if title:
            name = (title.group(1) or title.group(2) or "").strip() or None
        return {
            "glb": glb.group(0) if glb else None,
            "preview": prev.group(0) if prev else None,
            "licence": lic.group(0) if lic else None,
            "name": name,
            "author": user.group(1) if user else None,
        }

    # --- ResourceProvider --------------------------------------------------
    def health_check(self) -> dict:
        try:
            data = self._get_json(f"{BASE}/api/featured")
            return {"status": "ok", "featured": len(data.get("featured", []))}
        except Exception as exc:  # noqa: BLE001
            return {"status": "unavailable", "error": str(exc)}

    def search_assets(self, query: str, filters: dict | None = None) -> list[AssetMetadata]:
        filters = filters or {}
        limit = int(filters.get("limit", 48))
        q = (query or "").strip()
        if q:
            data = self._get_json(f"{BASE}/api/search/{urllib.parse.quote(q)}")
            items = data.get("results", [])
        else:
            data = self._get_json(f"{BASE}/api/featured")
            items = (data.get("featured") or []) + (data.get("newest") or [])
        out: list[AssetMetadata] = []
        for it in items[:limit]:
            if it.get("publicID"):
                out.append(self._meta_from_item(it))
        return out

    def get_asset_metadata(self, external_id: str) -> AssetMetadata:
        try:
            html = self._get(f"{BASE}/m/{external_id}")
        except Exception as exc:  # noqa: BLE001
            raise ProviderUnavailable(f"Poly Pizza page error: {exc}") from exc
        info = self._parse_model_page(html)
        return AssetMetadata(
            external_id=external_id,
            name=info["name"] or external_id,
            provider=self.provider_id,
            source_url=f"{BASE}/m/{external_id}",
            author=info["author"],
            tags=[],
            thumbnail_url=info["preview"],
            license=_lic(info["licence"]),
            raw={"page": {"glb": info["glb"]}},
        )

    def get_license(self, external_id: str) -> LicenseInfo:
        return self.get_asset_metadata(external_id).license or classify(None) and _lic(None)

    def get_download_options(self, external_id: str) -> list[DownloadOption]:
        html = self._get(f"{BASE}/m/{external_id}")
        info = self._parse_model_page(html)
        if not info["glb"]:
            raise ProviderError(f"no GLB found on Poly Pizza model {external_id}")
        return [DownloadOption(format="glb", url=info["glb"], note="direct .glb")]

    def download_asset(self, external_id: str, destination: str) -> str:
        opts = self.get_download_options(external_id)
        os.makedirs(destination, exist_ok=True)
        dest = os.path.join(destination, f"{external_id}.glb")
        safe_download(opts[0].url, dest, allowed_hosts=ALLOWED_HOSTS)
        return dest
