"""Database engine and session management helpers."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.db.base import Base

# Import models so SQLAlchemy metadata is populated before create_all.
from app.models import database as _database_models  # noqa: F401

engine = create_engine(settings.sqlalchemy_database_uri, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)


def initialize_database() -> None:
    """Initialize required extensions and create schema tables if missing."""
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS baseline_data_embedding_idx "
                "ON baseline_data USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS incoming_data_embedding_idx "
                "ON incoming_data USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
            )
        )
        connection.execute(
            text("CREATE INDEX IF NOT EXISTS retraining_jobs_status_idx ON retraining_jobs (status)")
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS retraining_jobs_idempotency_idx "
                "ON retraining_jobs (idempotency_key)"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS delayed_labels_created_at_idx "
                "ON delayed_labels (created_at DESC)"
            )
        )


def get_db_session() -> Generator[Session, None, None]:
    """Provide a managed database session for service and API layers."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
