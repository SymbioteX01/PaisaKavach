"""SQLAlchemy engine and session management (PostgreSQL/Supabase & SQLite fallback)."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.database.base import Base


def build_engine(database_url: str) -> Engine:
    if database_url.startswith("sqlite"):
        if not database_url.endswith(":memory:"):
            # Ensure parent directory exists for SQLite file paths.
            raw_path = database_url.replace("sqlite:///", "", 1)
            if raw_path and raw_path != ":memory:":
                Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            future=True,
        )

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_conn, _connection_record) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine

    return create_engine(database_url, pool_pre_ping=True, future=True)


_settings = get_settings()
engine = build_engine(_settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db(target_engine: Engine | None = None) -> None:
    # Ensure ORM models are imported before metadata.create_all.
    from app.models import entities as _entities  # noqa: F401

    Base.metadata.create_all(bind=target_engine or engine)


def get_db() -> Generator[Session, None, None]:
    # Safety guard for serverless cold starts where /tmp SQLite may start empty.
    if _settings.is_sqlite and not inspect(engine).has_table("cases"):
        init_db()
        from app.database.seed import seed_demo_data

        with SessionLocal() as seed_session:
            seed_demo_data(seed_session, force_reset=False)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
