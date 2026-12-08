"""Database engine, session management, and dependency injection."""

from collections.abc import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def _build_engine():
    settings = get_settings()
    url = settings.database_url
    if settings.app_env == "production" and url.startswith("sqlite"):
        raise ValueError(
            "DATABASE_URL is missing or empty in production. Set DATABASE_URL to your Supabase PostgreSQL connection string."
        )

    connect_args = {}
    engine_kwargs: dict = {
        "pool_pre_ping": True,
        "future": True,
    }
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    else:
        engine_kwargs["pool_size"] = 5
        engine_kwargs["max_overflow"] = 10

    try:
        engine = create_engine(url, connect_args=connect_args, **engine_kwargs)
    except ArgumentError as exc:
        raise ValueError(
            "Invalid DATABASE_URL format. Expected postgresql+psycopg://user:password@host:port/dbname?sslmode=require. "
            "If your database password contains special characters (@, #, :, /), URL-encode them (e.g. %40 for @)."
        ) from exc

    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _enable_sqlite_fks(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
