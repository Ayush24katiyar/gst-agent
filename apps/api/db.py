"""Database session management.

Single-tenant mode for now: every row is tagged with LOCAL_FIRM_ID, and the API
filters on it. Multi-user login/logout and real tenant switching come later.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./gst_agent.db")
LOCAL_FIRM_ID = "local-firm"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


if engine.url.get_backend_name() == "postgresql":

    @event.listens_for(engine, "connect")
    def _set_local_tenant(dbapi_connection, _connection_record) -> None:
        # Matches the row-level-security policy in infra/row_level_security.sql.
        cursor = dbapi_connection.cursor()
        cursor.execute("SET app.firm_id = 'local-firm'")
        cursor.close()


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
