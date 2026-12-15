"""Configuración de servidor, CORS, disponibilidad y supervisión del worker."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.config import Settings
from app.database import get_db
from app.main import app
from app.tasks.worker_health import worker_is_healthy


def production_settings(**changes):
    return Settings(_env_file=None, **{
        "secret_key": "production-test-key-only-not-a-real-secret",
        "app_env": "production", "frontend_url": "https://clinica.example.com", "debug": False,
        **changes,
    })


def test_production_derives_urls_and_only_allows_configured_origins():
    settings = production_settings(cors_origins=["https://admin.example.com/", "https://admin.example.com"])
    assert settings.booking_url == "https://clinica.example.com/reservar-cita"
    assert settings.allowed_cors_origins == ["https://clinica.example.com", "https://admin.example.com"]
    assert not settings.debug


@pytest.mark.parametrize("changes", [
    {"debug": True}, {"secret_key": "short"}, {"secret_key": "replace-with-a-long-random-secret"},
    {"frontend_url": "http://clinica.example.com"},
    {"frontend_url": "https://clinica.example.com/subpath"},
    {"booking_url": "http://localhost:4200/reservar-cita"},
    {"cors_origins": ["http://other.example.com"]},
    {"cors_origins": ["*"]}, {"cors_origins": ["https://*.example.com"]},
    {"cors_origins": ["https://admin.example.com/path"]},
])
def test_production_rejects_incompatible_configuration(changes):
    with pytest.raises(ValidationError):
        production_settings(**changes)


def test_development_preserves_local_frontend_origins():
    settings = Settings(_env_file=None, secret_key="test-only", app_env="development", frontend_url="http://localhost:4200")
    assert set(settings.allowed_cors_origins) == {"http://localhost:4200", "http://127.0.0.1:4200"}


def test_real_app_cors_rejects_unknown_origin():
    client = TestClient(app)
    allowed = client.options("/api/auth/login", headers={"Origin": "http://localhost:4200", "Access-Control-Request-Method": "POST"})
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:4200"
    rejected = client.options("/api/auth/login", headers={"Origin": "https://unconfigured.example.com", "Access-Control-Request-Method": "POST"})
    assert rejected.status_code == 400
    assert "access-control-allow-origin" not in rejected.headers


def test_readiness_checks_database_without_changing_liveness():
    client = TestClient(app)
    db = Mock()
    previous = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = lambda: db
    try:
        for path in ("/ready", "/api/ready"):
            response = client.get(path)
            assert response.status_code == 200 and response.json() == {"status": "ready"}
        db.execute.side_effect = OperationalError("SELECT 1", {}, Exception("private database details"))
        for path in ("/ready", "/api/ready"):
            response = client.get(path)
            assert response.status_code == 503 and response.json() == {"status": "unavailable"}
            assert "private" not in response.text
        assert client.get("/health").json() == {"status": "ok"}
    finally:
        if previous is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous


def test_worker_health_requires_recent_successful_cycle(tmp_path, monkeypatch):
    path = tmp_path / "heartbeat"
    settings = SimpleNamespace(worker_heartbeat_path=path, appointment_worker_interval_seconds=30)
    assert not worker_is_healthy(settings)
    path.touch()
    timestamp = path.stat().st_mtime
    monkeypatch.setattr("app.tasks.worker_health.time.time", lambda: timestamp + 119)
    assert worker_is_healthy(settings)
    monkeypatch.setattr("app.tasks.worker_health.time.time", lambda: timestamp + 121)
    assert not worker_is_healthy(settings)
