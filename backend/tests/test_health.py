"""Health endpoint tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_root_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "homeassist"
    assert payload["version"]


def test_api_health_returns_version(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "homeassist-api"
    assert payload["version"] == "0.1.0"


def test_readiness_reports_dependencies(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code in {200, 503}
    payload = response.json()
    assert "checks" in payload
    names = {item["name"] for item in payload["checks"]}
    assert names == {"mysql", "redis"}
    assert payload["version"]
