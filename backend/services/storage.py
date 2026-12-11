"""Local filesystem storage service.

All persisted paths are stored in the DB **relative to ``data_dir``** so the
whole ``data/`` tree can be moved/backed up as a unit. Absolute paths are
resolved only at read time via :meth:`abs_path`.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

from backend.config import get_settings

ASSET_SUBDIRS = ("source", "normalized", "preview", "thumbnails", "analysis", "textures")


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.settings.ensure_dirs()

    # --- asset layout ------------------------------------------------------
    def asset_dir(self, asset_id: str) -> Path:
        return self.settings.assets_dir / asset_id

    def ensure_asset_dirs(self, asset_id: str) -> Path:
        base = self.asset_dir(asset_id)
        for sub in ASSET_SUBDIRS:
            (base / sub).mkdir(parents=True, exist_ok=True)
        return base

    def subdir(self, asset_id: str, kind: str) -> Path:
        if kind not in ASSET_SUBDIRS:
            raise ValueError(f"unknown asset subdir {kind!r}")
        d = self.asset_dir(asset_id) / kind
        d.mkdir(parents=True, exist_ok=True)
        return d

    # --- helpers -----------------------------------------------------------
    @staticmethod
    def sha256_file(path: str | os.PathLike, chunk: int = 1 << 20) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for block in iter(lambda: fh.read(chunk), b""):
                h.update(block)
        return h.hexdigest()

    def abs_path(self, rel: str | os.PathLike | None) -> Path | None:
        if rel is None:
            return None
        return (self.settings.data_dir / rel).resolve()

    def rel_path(self, abs_path: str | os.PathLike) -> str:
        return str(Path(abs_path).resolve().relative_to(self.settings.data_dir.resolve()))

    @staticmethod
    def safe_join(base: Path, *parts: str) -> Path:
        """Join and ensure the result stays within ``base`` (anti path-traversal)."""
        base = base.resolve()
        target = base.joinpath(*parts).resolve()
        if not str(target).startswith(str(base)):
            raise ValueError("path traversal detected")
        return target

    def save_source_bytes(self, asset_id: str, filename: str, data: bytes) -> Path:
        dest = self.safe_join(self.subdir(asset_id, "source"), os.path.basename(filename))
        dest.write_bytes(data)
        return dest

    def copy_into_source(self, asset_id: str, src_path: str | os.PathLike) -> Path:
        src_path = Path(src_path)
        dest = self.safe_join(self.subdir(asset_id, "source"), src_path.name)
        shutil.copy2(src_path, dest)
        return dest

    def delete_asset(self, asset_id: str) -> None:
        d = self.asset_dir(asset_id)
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
