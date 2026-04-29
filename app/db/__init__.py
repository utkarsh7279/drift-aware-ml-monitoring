"""Database access package."""

from collections.abc import Generator

from sqlalchemy.orm import Session


def initialize_database() -> None:
	"""Initialize DB schema through the session module."""
	from app.db.session import initialize_database as _initialize_database

	_initialize_database()


def get_db_session() -> Generator[Session, None, None]:
	"""Yield a request-scoped SQLAlchemy session."""
	from app.db.session import get_db_session as _get_db_session

	yield from _get_db_session()

__all__ = ["initialize_database", "get_db_session"]
