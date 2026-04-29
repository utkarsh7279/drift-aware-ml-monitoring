"""Structured logging helpers for the API service."""

import logging


def configure_logging() -> None:
    """Configure consistent structured-like logging format."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
