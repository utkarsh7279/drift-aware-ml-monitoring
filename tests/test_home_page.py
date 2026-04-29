"""Tests for the public landing page."""

from app.api.routes.home import build_homepage_html, home


def test_homepage_html_includes_responsive_meta() -> None:
    """The landing page should include mobile viewport support."""
    html = build_homepage_html()

    assert '<meta name="viewport" content="width=device-width, initial-scale=1" />' in html
    assert "Drift-Aware ML Monitoring Pipeline" in html
    assert ".hero-grid" in html


def test_home_route_returns_html_response() -> None:
    """The root route should return a browsable HTML response."""
    response = home()

    assert response.status_code == 200
    assert response.media_type == "text/html"