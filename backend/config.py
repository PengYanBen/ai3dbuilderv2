"""Application configuration.

All paths are resolved relative to the project root so the app behaves the
same regardless of the current working directory.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root = directory that contains the ``backend`` package and ``data``.
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="A3DL_", env_file=".env", extra="ignore")

    app_name: str = "AI 3D Asset Library"
    app_version: str = "1.0.0"

    # --- storage -----------------------------------------------------------
    data_dir: Path = DATA_DIR
    database_url: str = f"sqlite:///{(DATA_DIR / 'database' / 'app.db').as_posix()}"

    # --- networking / downloads -------------------------------------------
    download_timeout: int = 60               # seconds per HTTP request
    max_download_bytes: int = 500 * 1024 * 1024  # 500 MB hard ceiling
    allowed_download_schemes: tuple[str, ...] = ("http", "https")

    # --- task worker -------------------------------------------------------
    worker_enabled: bool = True
    worker_poll_interval: float = 0.5
    task_max_attempts: int = 3

    # --- external provider toggles ----------------------------------------
    polyhaven_enabled: bool = True
    ambientcg_enabled: bool = True
    polypizza_enabled: bool = True
    sketchfab_enabled: bool = False
    sketchfab_api_token: str | None = None
    enable_network_providers: bool = True  # tests set A3DL_ENABLE_NETWORK_PROVIDERS=false

    @property
    def assets_dir(self) -> Path:
        return self.data_dir / "assets"

    @property
    def downloads_dir(self) -> Path:
        return self.data_dir / "downloads"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    def ensure_dirs(self) -> None:
        for p in (
            self.data_dir,
            self.assets_dir,
            self.downloads_dir,
            self.cache_dir,
            self.logs_dir,
            self.data_dir / "database",
        ):
            p.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
