"""SQLAlchemy engine and session factory.

A single engine is created per process. Sessions are short-lived scoped
contexts created via :func:`session_scope`.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from ..config.paths import DB_PATH, ensure_dirs


_engine: Optional[Engine] = None
_SessionFactory: Optional[sessionmaker[Session]] = None


def _build_url(db_path: Path) -> str:
    return f"sqlite:///{db_path.as_posix()}"


def init_engine(db_path: Optional[Path] = None) -> Engine:
    """Initialise the global engine. Safe to call repeatedly."""
    global _engine, _SessionFactory
    if _engine is not None and db_path is None:
        return _engine

    ensure_dirs()
    target = db_path or DB_PATH
    _engine = create_engine(
        _build_url(target),
        echo=False,
        future=True,
    )
    _SessionFactory = sessionmaker(bind=_engine, expire_on_commit=False, future=True)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        return init_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    if _SessionFactory is None:
        init_engine()
    assert _SessionFactory is not None
    return _SessionFactory


@contextmanager
def session_scope() -> Iterator[Session]:
    """Commit on success, rollback on error, always close."""
    factory = get_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
