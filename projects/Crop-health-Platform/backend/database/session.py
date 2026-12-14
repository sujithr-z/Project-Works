# backend/database/session.py

"""
SQLAlchemy database engine and session configuration.

This module provides the shared database connection infrastructure
for the Crop Health Surveillance and Early Warning Platform.

Responsibilities:
- Create the SQLAlchemy engine from application settings.
- Provide the SessionLocal session factory.

Schema creation and migrations are handled by Alembic.
SQLAlchemy models are defined separately under backend/models/.

Lazy initialization note:
    The engine and SessionLocal are created on first use of get_db()
    or get_engine(). This keeps every module importable even when the
    psycopg2 PostgreSQL driver or live database is unavailable, which
    is essential for lint/test environments and staged integration
    audits where only subsets of the system are exercised.
"""

from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.config.settings import settings


# ---------------------------------------------------------------------------
# Lazy engine + SessionLocal
# ---------------------------------------------------------------------------

_engine = None
_SessionLocal = None


def get_engine():
    """Return the SQLAlchemy engine, creating it on first call."""
    global _engine
    if _engine is None:
        _engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
        )
    return _engine


def _get_session_factory():
    """Return the sessionmaker, binding the engine on first call."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
        )
    return _SessionLocal


# Compatibility exports (referenced by downstream code as ``session.engine``
# / ``session.SessionLocal``). First access triggers lazy init.
class _LazyEngineProxy:
    def __getattr__(self, item):
        return getattr(get_engine(), item)

    def __repr__(self):
        return repr(get_engine())


engine = _LazyEngineProxy()


class _LazySessionLocalProxy:
    def __call__(self, *args, **kwargs) -> Session:
        return _get_session_factory()(*args, **kwargs)

    def __repr__(self):
        return repr(_get_session_factory())


SessionLocal = _LazySessionLocalProxy()


# ---------------------------------------------------------------------------
# get_db() dependency
# ---------------------------------------------------------------------------

def get_db() -> Iterator[Session]:
    """FastAPI dependency that yields a per-request SQLAlchemy session."""
    db = _get_session_factory()()
    try:
        yield db
    finally:
        db.close()