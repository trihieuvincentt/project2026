"""Contract tests for the vanilla web UI (static files exist and are safe)."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


@pytest.fixture
def web_client(clean_env, monkeypatch):
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")
    return TestClient(create_app())


def test_static_index_served(web_client) -> None:
    resp = web_client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


def test_static_assets_served(web_client) -> None:
    assert web_client.get("/static/style.css").status_code == 200
    assert web_client.get("/static/app.js").status_code == 200


def test_ui_escapes_untrusted_text() -> None:
    """Every innerHTML assignment must go through DOMPurify sanitization."""
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    # Must use textContent for result payloads
    assert "textContent" in app_js
    inner_html_lines = [ln for ln in app_js.splitlines() if "innerHTML" in ln and "=" in ln]
    assert inner_html_lines, "expected at least one sanitized markdown render path"
    for ln in inner_html_lines:
        assert "DOMPurify.sanitize" in ln, f"unsanitized innerHTML assignment: {ln.strip()}"


def test_ui_loads_dompurify() -> None:
    index_html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert "dompurify" in index_html.lower()


def test_ui_includes_marked_and_katex() -> None:
    index_html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert "marked" in index_html
    assert "katex" in index_html.lower()


def test_ui_calls_expected_endpoints() -> None:
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    # Verify expected endpoints exist in the JS file
    for endpoint in ("/api/health", "/api/ingest", "/api/search", "/api/docs/"):
        assert endpoint in app_js


def test_ui_renders_image_results_from_images_route() -> None:
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    assert 'content_type === "image"' in app_js or 'content_type == "image"' in app_js
    assert "/images/" in app_js


def test_ui_image_source_is_encoded_not_interpolated_raw() -> None:
    """image_ref comes from the index; it must be URL-encoded and set via a
    property assignment, never concatenated into innerHTML."""
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    assert "encodeURIComponent" in app_js
    image_html = [ln for ln in app_js.splitlines() if "img" in ln and "innerHTML" in ln]
    assert image_html == [], "image markup must be built with createElement, not innerHTML"
