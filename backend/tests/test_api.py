from fastapi.testclient import TestClient

from octavera.api import app
from octavera.managers import MANAGERS

c = TestClient(app)
R = {k: 8 for k in ["problem_importance", "audience_potential", "differentiation", "monetization",
                    "development_simplicity", "free_feasibility", "viral_potential", "scalability"]}


def test_health_criteria_managers():
    assert c.get("/health").json()["status"] == "ok"
    assert sum(x["weight"] for x in c.get("/api/v1/criteria").json()) == 100
    assert len(c.get("/api/v1/managers").json()) == 8 == len(MANAGERS)


def test_score_endpoint_computes_in_code():
    r = c.post("/api/v1/score", json={"manager_ratings": {"a": R}}).json()
    assert r["overall"] == 80 and r["band"] == "strong" and r["evidence_confidence"] == 0


def test_score_rejects_bad_input():
    bad = dict(R, scalability=11)
    assert c.post("/api/v1/score", json={"manager_ratings": {"a": bad}}).status_code == 422
    assert c.post("/api/v1/score", json={"manager_ratings": {}}).status_code == 422
    assert c.post("/api/v1/score", json={"manager_ratings": {"a": R}, "veto_reasons": ["x"]}).status_code == 422


def test_veto_through_api():
    r = c.post("/api/v1/score", json={"manager_ratings": {"a": R}, "veto_reasons": ["illegal"]}).json()
    assert r["band"] == "vetoed"


def test_live_endpoint_503_without_provider(monkeypatch=None):
    import os
    for k in ("GEMINI_API_KEY", "GEMINI_MODEL", "OLLAMA_MODEL"):
        os.environ.pop(k, None)
    r = c.post("/api/v1/score/live", json={"idea_text": "a water reminder app"})
    assert r.status_code == 503 and "not configured" in r.json()["detail"]


def test_live_endpoint_with_fake_router():
    import json
    from octavera import api
    from octavera.providers.base import ProviderResponse, ProviderRouter, OutboundGuard

    ratings = {k: 8 for k, _ in __import__("octavera.scoring", fromlist=["CRITERIA"]).CRITERIA}

    class Fake:
        name = "fake"

        def generate(self, request, timeout_s):
            return ProviderResponse("fake", "m", json.dumps({"ratings": ratings}), 1, 1)

    original = api.build_router_from_env if hasattr(api, "build_router_from_env") else None
    import octavera.providers as prov
    old = prov.build_router_from_env
    prov.build_router_from_env = lambda env=None, store=None: ProviderRouter(providers=[Fake()], guard=OutboundGuard(), retries=0)
    try:
        import importlib
        importlib.reload(api)
        from fastapi.testclient import TestClient
        c2 = TestClient(api.app)
        r = c2.post("/api/v1/score/live", json={"idea_text": "a water reminder app"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["overall"] == 80 and body["band"] == "strong"
        assert len(body["manager_reports"]) == 7
    finally:
        prov.build_router_from_env = old
        import importlib
        importlib.reload(api)
