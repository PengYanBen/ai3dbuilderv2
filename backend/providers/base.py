"""ResourceProvider interface + shared models + SSRF-safe download helper.

Every resource site is implemented as an isolated adapter behind this
interface. Adding a new source = implement ResourceProvider + register it.
"""
from __future__ import annotations

import ipaddress
import os
import socket
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


class ProviderError(Exception):
    pass


class ProviderUnavailable(ProviderError):
    pass


class DownloadNotPermitted(ProviderError):
    pass


@dataclass
class LicenseInfo:
    name: str
    spdx_id: str | None
    url: str | None
    commercial_use: bool | None
    download_permission: str = "unknown"  # allowed|denied|unknown
    evidence: str | None = None


@dataclass
class AssetMetadata:
    external_id: str
    name: str
    provider: str
    source_url: str | None = None
    author: str | None = None
    categories: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    thumbnail_url: str | None = None
    download_count: int | None = None
    dimensions: list[float] | None = None
    polycount: int | None = None
    license: LicenseInfo | None = None
    raw: dict | None = None


@dataclass
class DownloadOption:
    format: str
    url: str
    size_bytes: int | None = None
    includes: list[str] = field(default_factory=list)
    note: str | None = None


class ResourceProvider(ABC):
    provider_id: str

    @abstractmethod
    def provider_name(self) -> str: ...

    @abstractmethod
    def health_check(self) -> dict: ...

    @abstractmethod
    def search_assets(self, query: str, filters: dict | None = None) -> list[AssetMetadata]: ...

    @abstractmethod
    def get_asset_metadata(self, external_id: str) -> AssetMetadata: ...

    @abstractmethod
    def get_license(self, external_id: str) -> LicenseInfo: ...

    @abstractmethod
    def get_download_options(self, external_id: str) -> list[DownloadOption]: ...

    @abstractmethod
    def download_asset(self, external_id: str, destination: str) -> str: ...

    def normalize_metadata(self, metadata: AssetMetadata) -> dict:
        return {
            "external_id": metadata.external_id,
            "name": metadata.name,
            "provider": metadata.provider,
            "source_url": metadata.source_url,
            "author": metadata.author,
            "categories": metadata.categories,
            "tags": metadata.tags,
            "thumbnail_url": metadata.thumbnail_url,
            "download_count": metadata.download_count,
            "dimensions": metadata.dimensions,
            "polycount": metadata.polycount,
            "license": metadata.license.__dict__ if metadata.license else None,
        }


# --- SSRF-safe download ---------------------------------------------------
_PRIVATE_NETWORKS = [
    ipaddress.ip_network(n)
    for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8",
              "169.254.0.0/16", "::1/128", "fc00::/7", "fe80::/10")
]


def _assert_public_host(host: str) -> None:
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise ProviderError(f"cannot resolve host {host!r}: {exc}") from exc
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if any(ip in net for net in _PRIVATE_NETWORKS):
            raise ProviderError(f"refusing to download from private/reserved address {addr}")


def safe_download(url: str, dest: str | os.PathLike, *, allowed_hosts: set[str] | None = None,
                  max_bytes: int = 500 * 1024 * 1024, timeout: int = 60) -> int:
    """Download a URL to ``dest`` with SSRF, scheme and size guards.

    Returns the number of bytes written.
    """
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ProviderError(f"unsupported scheme {parsed.scheme!r}")
    host = parsed.hostname or ""
    if allowed_hosts is not None and host not in allowed_hosts:
        raise ProviderError(f"host {host!r} not in allow-list {sorted(allowed_hosts)}")
    _assert_public_host(host)

    total = 0
    req = urllib.request.Request(url, headers={"User-Agent": "ai3d-asset-lib/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            # guard redirect to a private host
            final_host = urllib.parse.urlparse(resp.geturl()).hostname or ""
            if final_host != host:
                _assert_public_host(final_host)
            declared = resp.headers.get("Content-Length")
            if declared and int(declared) > max_bytes:
                raise ProviderError(f"content-length {declared} exceeds max {max_bytes}")
            with open(dest, "wb") as fh:
                while True:
                    chunk = resp.read(64 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise ProviderError(f"download exceeded max_bytes {max_bytes}")
                    fh.write(chunk)
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ProviderError(f"download failed: {exc}") from exc
    return total
