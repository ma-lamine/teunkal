"""
Tests basiques pour Teunkal.
Lance avec : pytest tests/ -v
"""
import pytest
import os


@pytest.fixture
def app():
    os.environ.setdefault("DB_HOST", "localhost")
    os.environ.setdefault("POSTGRES_DB", "teunkal_test")
    os.environ.setdefault("POSTGRES_USER", "teunkal")
    os.environ.setdefault("POSTGRES_PASSWORD", "teunkal_pass")
    os.environ.setdefault("SECRET_KEY", "test-secret")
    os.environ.setdefault("YOUTUBE_API_KEY", "")
    os.environ.setdefault("ANTHROPIC_API_KEY", "")

    from app import create_app
    from app.config import Config

    class TestConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = (
            f"postgresql://{os.environ['POSTGRES_USER']}:"
            f"{os.environ['POSTGRES_PASSWORD']}@"
            f"{os.environ['DB_HOST']}:5432/"
            f"{os.environ['POSTGRES_DB']}"
        )

    application = create_app(TestConfig)
    with application.app_context():
        from app.extensions import db
        db.create_all()
        yield application
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


# ── Tests ─────────────────────────────────────────────────────────

def test_index_returns_200(client):
    resp = client.get("/")
    assert resp.status_code == 200


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"


def test_summarize_missing_url(client):
    resp = client.post("/summarize", json={})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_summarize_invalid_url(client):
    resp = client.post("/summarize", json={"url": "not_a_youtube_url"})
    assert resp.status_code == 400


def test_extract_video_id():
    from app.services import extract_video_id

    assert extract_video_id("dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://example.com") is None


def test_api_summaries_empty(client):
    resp = client.get("/api/summaries")
    assert resp.status_code == 200
    assert resp.get_json() == []
