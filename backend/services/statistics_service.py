"""System statistics & storage usage."""
from __future__ import annotations

from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.repositories.asset_repository import AssetRepository


def _du(path) -> int:
    total = 0
    try:
        for root, _dirs, files in __import__("os").walk(path):
            for f in files:
                try:
                    total += __import__("os").path.getsize(__import__("os").path.join(root, f))
                except OSError:
                    pass
    except Exception:
        pass
    return total


class StatisticsService:
    def statistics(self, db: Session) -> dict:
        return AssetRepository(db).stats()

    def storage(self, db: Session) -> dict:
        s = get_settings()
        return {
            "data_dir": str(s.data_dir),
            "assets_bytes": _du(s.assets_dir),
            "downloads_bytes": _du(s.downloads_dir),
            "cache_bytes": _du(s.cache_dir),
            "total_bytes": _du(s.data_dir),
        }
