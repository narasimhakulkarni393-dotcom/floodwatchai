"""SQLAlchemy database engine and session management."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    url = settings.database_url
    connect_args = {}
    kwargs: dict = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    elif url.startswith(("postgres://", "postgresql://")):
        # Neon's DATABASE_URL is the pooled (PgBouncer) endpoint. Keep a tiny per-instance
        # pool so warm serverless instances reuse their TLS connection instead of reconnecting.
        url = "postgresql+psycopg://" + url.split("://", 1)[1]
        kwargs = {"pool_size": 2, "max_overflow": 3, "pool_recycle": 240, "pool_pre_ping": True}
        connect_args["prepare_threshold"] = None  # PgBouncer transaction mode: no prepared stmts
    return create_engine(url, connect_args=connect_args, **kwargs)


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
