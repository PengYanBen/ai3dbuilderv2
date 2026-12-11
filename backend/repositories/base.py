"""Repository layer — the only place business code touches the ORM.

Swapping SQLite for PostgreSQL (or any SQLAlchemy dialect) requires no change
in services as long as they go through these repositories.
"""
from __future__ import annotations

from sqlalchemy.orm import Session


class BaseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db
