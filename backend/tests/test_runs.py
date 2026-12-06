"""Batch 1: honest manager-run records. Fake providers only, no network."""
import json
import os

import pytest
from fastapi.testclient import TestClient

from octavera.api import app
from octavera.collaboration import run_evaluation, state_to_dict
from octavera.livestore import LiveStore
from octavera.providers.base import OutboundGuard, ProviderError, ProviderRequest, ProviderResponse, ProviderRouter
from octavera.runs import build_run
from tests.test_collaboration import APPROVE, IDEA, rating

ALL = ["innovation", "market_research", "business", "cto", "creative", "development", "qa_security", "ceo"]


def make_router(fail=(), model="nemotron-x"):
    class Fake:
        name = "openrouter"

        def generate(self, req: ProviderRequest, t):
            if req.manager in fail:
                raise ProviderError("boom")
            if req.manager == "ceo":
                return ProviderResponse("openrouter", model, APPROVE, 10, 5)
            return ProviderResponse("openrouter", model, rating(8), 10, 5)

    return ProviderRouter(providers=[Fake()], guard=OutboundGuard(), retries=0)


def run(fail=()):
    r = make_router(fail)
    st = state_to_dict(run_evaluation(r, IDEA, r))
    return build_run("evaluate", IDEA, [st], r.usage_log)


def test_complete_run_has_provider_model_tokens_per_manager():
    rec = run()
    assert rec["status"] == "complete" and rec["managers_ok"] == 8
    assert set(rec["managers"]) == set(ALL)
    m = rec["managers"]["cto"]
    assert m["status"] == "ok" and m["providers"] == {"openrouter": 1} and m["models"] == ["nemotron-x"] and m["tokens"] == 15
    assert "ms" not in m and m["avg_ms"] >= 0


def test_failed_manager_makes_run_partial_and_is_never_ok():
    rec = run(fail=("business",))
    assert rec["status"] == "partial"
    b = rec["managers"]["business"]
    assert b["status"] == "failed" and b["error"] and b["calls"] == 0
    assert rec["managers"]["ceo"]["status"] == "not_run"  # blocked before the CEO step: shown as not run, not as ok
    assert rec["managers_ok"] < 8


def test_no_usage_means_not_ok_even_if_status_says_done():
    st = {"manager_status": {k: "done" for k in ALL}, "manager_errors": {}}
    rec = build_run("evaluate", "x", [st], [])
    assert rec["status"] == "failed" and all(m["status"] == "not_run" for m in rec["managers"].values())


def test_error_run_with_no_evaluations_is_failed():
    rec = build_run("discover", "t", [], [], error="all providers unavailable")
    assert rec["status"] == "failed" and rec["error"] and rec["evaluations"] == 0


def test_store_roundtrip_and_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("OCTAVERA_DATA_DIR", str(tmp_path))
    c = TestClient(app)
    assert c.get("/api/v1/runs/latest").status_code == 404
    assert c.get("/api/v1/runs").json() == {"runs": [], "count": 0}
    s = LiveStore(os.path.join(tmp_path, "octavera.db"))
    a, b = run(), run(fail=("cto",))
    a["at"], b["at"] = 100, 200
    s.save_run(a)
    s.save_run(b)
    assert c.get("/api/v1/runs/latest").json()["id"] == b["id"]
    got = c.get("/api/v1/runs?limit=5").json()
    assert got["count"] == 2 and [r["status"] for r in got["runs"]] == ["partial", "complete"]


def test_evaluate_endpoint_records_a_run(tmp_path, monkeypatch):
    monkeypatch.setenv("OCTAVERA_DATA_DIR", str(tmp_path))
    r = make_router()
    monkeypatch.setattr("octavera.providers.build_router_from_env", lambda env=None, store=None: r)
    monkeypatch.setattr("octavera.providers.build_ceo_router_from_env", lambda env=None, store=None: r)
    c = TestClient(app)
    assert c.post("/api/v1/evaluate", json={"idea_text": IDEA}).status_code == 200
    latest = c.get("/api/v1/runs/latest").json()
    assert latest["kind"] == "evaluate" and latest["status"] == "complete" and latest["managers"]["ceo"]["status"] == "ok"


def test_same_provider_fallback_model_is_tried_and_logged():
    from octavera.providers.openai_compat import CHAIN_SPECS, build_openai_compat_all
    spec = next(s for s in CHAIN_SPECS if s["name"] == "openrouter")
    ps = build_openai_compat_all(spec, {"OPENROUTER_API_KEY": "k", "OPENROUTER_MODEL": "a:free", "OPENROUTER_MODELS": "b:free, a:free,c:free"})
    assert [p.model for p in ps] == ["a:free", "b:free", "c:free"]

    class Seq:
        name = "openrouter"
        def __init__(self, model, ok): self.model, self.ok = model, ok
        def generate(self, req, t):
            if not self.ok:
                raise ProviderError("limit")
            return ProviderResponse("openrouter", self.model, "x", 1, 1)

    r = ProviderRouter(providers=[Seq("a:free", False), Seq("b:free", True)], guard=OutboundGuard(), retries=0)
    from octavera.providers.base import ProviderRequest as PR
    resp = r.generate(PR(manager="cto", idea_text="idea", instruction="rate"))
    assert resp.model == "b:free" and r.usage_log[0]["fell_back_from"] == ["openrouter:a:free"]


def test_registry_never_exposes_keys_and_marks_unconfirmed(tmp_path, monkeypatch):
    monkeypatch.setenv("OCTAVERA_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-secret-123")
    c = TestClient(app)
    body = c.get("/api/v1/providers/registry", headers={"X-OpenRouter-Key": "sk-secret-123"})
    assert body.status_code == 200 and "sk-secret-123" not in body.text
    by = {p["provider"]: p for p in body.json()["providers"]}
    assert by["openrouter"]["configured"] is True and by["gemini"]["configured"] is False
    assert by["groq"]["privacy"]["trains"] == "not_stated" and by["nvidia"]["privacy"]["trains"] == "yes" and by["cloudflare"]["privacy"]["source"].startswith("https://")
