"""Schema bootstrap. Runs `create_all` for V1; no migration framework."""

from __future__ import annotations

from sqlalchemy import event
from sqlalchemy.engine import Engine

from ..models import Base
from .session import get_engine, init_engine


SCHEMA_VERSION = 1


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:  # noqa: ANN001
    """Enable foreign keys on every SQLite connection."""
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:
        # Non-SQLite drivers will not need this; ignore failures safely.
        pass


def initialize_database() -> None:
    init_engine()
    engine = get_engine()
    Base.metadata.create_all(engine)
