"""Unit tests for API key enforcement dependency."""

import pytest
from fastapi import HTTPException

from app.api.security import require_api_key
from app.config import settings


def test_require_api_key_accepts_valid_key() -> None:
    """Valid API key should pass without exceptions."""
    require_api_key(x_api_key=settings.api_key)


def test_require_api_key_rejects_invalid_key() -> None:
    """Invalid API key should be rejected with 401."""
    with pytest.raises(HTTPException) as exc:
        require_api_key(x_api_key="invalid")

    assert exc.value.status_code == 401
