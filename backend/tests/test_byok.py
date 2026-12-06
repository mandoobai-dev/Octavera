import json

from fastapi.testclient import TestClient

from octavera import byok
from octavera.api import app

c = TestClient(app)
SERVER_KEYS = ("GEMINI_API_KEY", "GROQ_API_KEY", "CF_API_TOKEN", "CF_ACCOUNT_ID", "OPENROUTER_API_KEY",
               "NVIDIA_API_KEY", "OLLAMA_MODEL", "GITHUB_TOKEN")


def _host_with_keys(monkeypatch):
    monkeypatch.delenv("OCTAVERA_SERVER_KEYS", raising=False)
    monkeypatch.delenv("OCTAVERA_API_KEY", raising=False)
    for k in SERVER_KEYS:
        monkeypatch.setenv(k, "host-secret-" + k)
    monkeypatch.setenv("GEMINI_MODEL", "m")


def test_host_keys_are_ignored_by_default(monkeypatch):
    _host_with_keys(monkeypatch)
    for path, body in (("/api/v1/score/live", {"idea_text": "a habit app"}),
                       ("/api/v1/evaluate", {"idea_text": "a habit app"}),
                       ("/api/v1/discover", {"text": "habits"})):
        r = c.post(path, json=body)
        assert r.status_code == 503, path
        assert "Settings" in r.json()["detail"]
        assert "host-secret" not in r.text


def test_registry_shows_nothing_configured_without_headers(monkeypatch):
    _host_with_keys(monkeypatch)
    r = c.get("/api/v1/providers/registry").json()
    assert not any(p["configured"] for p in r["providers"])
    assert "host-secret" not in json.dumps(r)


def test_request_env_uses_only_header_keys(monkeypatch):
    _host_with_keys(monkeypatch)
    from starlette.requests import Request
    scope = {"type": "http", "headers": [(b"x-groq-key", b"user-groq"), (b"x-gemini-key", b"user-gem")]}
    env = byok.request_env(Request(scope))
    assert env["GROQ_API_KEY"] == "user-groq" and env["GEMINI_API_KEY"] == "user-gem"
    assert "OPENROUTER_API_KEY" not in env and "CF_API_TOKEN" not in env
    assert "GITHUB_TOKEN" not in env and "OLLAMA_MODEL" not in env
    assert env["GEMINI_MODEL"] == "m"


def test_header_key_makes_registry_configured_and_is_not_echoed(monkeypatch):
    _host_with_keys(monkeypatch)
    r = c.get("/api/v1/providers/registry", headers={"X-Groq-Key": "user-groq-123"})
    data = r.json()
    assert [p["provider"] for p in data["providers"] if p["configured"]] == ["groq"]
    assert "user-groq-123" not in r.text
    assert "user-groq-123" not in c.get("/api/v1/providers/usage", headers={"X-Groq-Key": "user-groq-123"}).text


def test_header_keys_drive_live_scoring_with_a_fake_transport(monkeypatch):
    _host_with_keys(monkeypatch)
    seen = {}

    def fake_run(router, idea):
        seen["keys"] = sorted({getattr(p, "_key", "") for p in router.providers})
        seen["names"] = [p.name for p in router.providers]
        raise __import__("octavera.providers", fromlist=["x"]).AllProvidersUnavailable({"fake": "stop here"})
    monkeypatch.setattr("octavera.orchestrator.run_live_scoring", fake_run)
    r = c.post("/api/v1/score/live", json={"idea_text": "a habit app"}, headers={"X-Groq-Key": "user-groq-123"})
    assert r.status_code == 503
    assert seen["keys"] == ["user-groq-123"] and seen["names"] == ["groq"]
    assert "user-groq-123" not in r.text and "host-secret" not in r.text


def test_builds_are_off_without_owner_flag(monkeypatch):
    _host_with_keys(monkeypatch)
    r = c.post("/api/v1/builds", json={"idea": {"name": "x"}})
    assert r.status_code == 403


def test_owner_flag_restores_host_keys(monkeypatch):
    _host_with_keys(monkeypatch)
    monkeypatch.setenv("OCTAVERA_SERVER_KEYS", "1")
    from starlette.requests import Request
    env = byok.request_env(Request({"type": "http", "headers": []}))
    assert env["GROQ_API_KEY"] == "host-secret-GROQ_API_KEY"
