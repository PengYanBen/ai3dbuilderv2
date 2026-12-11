"""Database engine, session factory and declarative base.

The default backend is SQLite for zero-config local development. Business
code talks to the DB only through the repository layer, so swapping in
PostgreSQL is a matter of changing ``settings.database_url`` to e.g.
``postgresql+psycopg://user:pass@host/db``.
"""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.config import get_settings

_settings = get_settings()

connect_args = {}
if _settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    _settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """FastAPI dependency that yields a scoped session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. (Alembic migrations live in ``migrations/``.)"""
    # Import models so they register on Base.metadata.
    from backend.models import entities  # noqa: F401

    Base.metadata.create_all(bind=engine)
