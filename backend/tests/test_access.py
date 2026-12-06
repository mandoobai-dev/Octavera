from fastapi.testclient import TestClient

from octavera.api import app

c = TestClient(app)


def test_open_when_no_key_configured(monkeypatch):
    monkeypatch.delenv("OCTAVERA_API_KEY", raising=False)
    assert c.get("/api/v1/stats").status_code == 200
    assert c.get("/health").status_code == 200


def test_protected_routes_need_key_when_configured(monkeypatch):
    monkeypatch.setenv("OCTAVERA_API_KEY", "synthetic-test-key")
    assert c.get("/api/v1/stats").status_code == 401
    assert c.get("/api/v1/ideas").status_code == 401
    assert c.post("/api/v1/discover", json={"text": "x"}).status_code == 401
    assert c.post("/api/v1/builds", json={}).status_code == 401
    assert c.get("/api/v1/stats", headers={"X-Octavera-Key": "wrong"}).status_code == 401
    assert c.get("/api/v1/stats", headers={"X-Octavera-Key": "synthetic-test-key"}).status_code == 200
    assert c.get("/api/v1/ideas/", headers={"X-Octavera-Key": ""}).status_code == 401


def test_public_routes_stay_open_with_key_configured(monkeypatch):
    monkeypatch.setenv("OCTAVERA_API_KEY", "synthetic-test-key")
    assert c.get("/health").status_code == 200
    assert c.get("/api/v1/criteria").status_code == 200
    assert c.get("/api/v1/managers").status_code == 200
