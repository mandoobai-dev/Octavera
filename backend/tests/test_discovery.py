"""M3 discovery and research: fake fetchers and providers, no network."""
import json

import pytest

from octavera.collaboration import run_evaluation
from octavera.discovery import (IdeaError, IdeaStore, generate_ideas, parse_ideas, split_duplicates, validate_idea)
from octavera.pipeline import discover_and_evaluate
from octavera.providers.base import OutboundGuard, ProviderError, ProviderResponse, ProviderRouter
from octavera.research import ConnectorError, ResearchCache, ResearchRunner, clean_query, default_connectors

CRIT = ["problem_importance", "audience_potential", "differentiation", "monetization",
        "development_simplicity", "free_feasibility", "viral_potential", "scalability"]


def idea(name="Pocket Budget", desc="Track spending offline with simple envelopes.", problem="People overspend without noticing.", **kw):
    d = {"name": name, "description": desc, "problem": problem, "audience": "students",
         "features": ["envelopes", "export"], "category": "personal_organization",
         "competitors": [], "differentiation": "fully offline", "monetization": ["free"],
         "complexity": "low", "effort": "2 weeks", "free_feasibility": "local storage only",
         "risks": ["crowded"], "search_terms": "budget tracker"}
    d.update(kw)
    return d


def fake_fetch(url, headers=None):
    if "api.github.com" in url:
        return {"total_count": 120, "items": [{"full_name": "a/b", "stargazers_count": 50}]}
    if "pub.dev" in url:
        return {"packages": [{"package": "x"}, {"package": "y"}]}
    if "npmjs" in url:
        return {"total": 7, "objects": [{"package": {"name": "n"}, "downloads": {"weekly": 3}}]}
    if "stackexchange" in url:
        return {"total": 42}
    raise ConnectorError("unexpected")


def runner():
    return ResearchRunner(default_connectors(), fake_fetch, sleep=lambda s: None)


def test_connectors_produce_sourced_findings():
    f, errs = runner().run("budget tracker")
    assert not errs and {x.connector for x in f} == {"github", "pubdev", "npm", "stackoverflow"}
    for x in f:
        assert x.url.startswith("https://") and x.retrieved_at and x.excerpt
    assert "not user demand" in [x for x in f if x.connector == "stackoverflow"][0].excerpt


def test_failing_connector_is_reported_not_invented():
    def bad(url, headers=None):
        if "npmjs" in url:
            raise ConnectorError("HTTP 500 from registry.npmjs.org")
        return fake_fetch(url)
    f, errs = ResearchRunner(default_connectors(), bad, sleep=lambda s: None).run("budget tracker")
    assert "npm" in errs and all(x.connector != "npm" for x in f)


def test_cache_avoids_second_request():
    calls = []
    def counting(url, headers=None):
        calls.append(url)
        return fake_fetch(url)
    r = ResearchRunner(default_connectors(), counting, sleep=lambda s: None)
    r.run("budget tracker"); n = len(calls); r.run("budget tracker")
    assert len(calls) == n


@pytest.mark.parametrize("bad", ["me@x.com", "https://x.com", "call 0123456789012", "a b c d e f", "../etc", ""])
def test_query_privacy_guard(bad):
    with pytest.raises(Exception):
        clean_query(bad)


def test_disabled_connector_not_run_and_unknown_rejected():
    assert [c.name for c in default_connectors(["npm"])] == ["npm"]
    with pytest.raises(ValueError):
        default_connectors(["reddit"])


def test_ai_cannot_vouch_for_its_own_evidence():
    resp = {"ratings": {k: 7 for k in CRIT}, "evidence": [{"criterion": "monetization", "kind": "verified",
            "source_domain": "x.com", "url": "https://x.com/a", "retrieved_on": "2026-12-04", "excerpt": "big market"}]}
    class P:
        name = "fake"
        def generate(self, req, t):
            if req.manager == "ceo":
                return ProviderResponse("f", "m", json.dumps({"recommendation": "approve", "rationale": "ok"}))
            return ProviderResponse("f", "m", json.dumps(resp))
    rt = ProviderRouter(providers=[P()], guard=OutboundGuard(), retries=0)
    f, _ = runner().run("budget tracker")
    st = run_evaluation(rt, "A budget app.", findings=f)
    assert st.score.evidence_confidence > 0  # from code-fetched findings only
    st2 = run_evaluation(rt, "A budget app.")
    assert st2.score.evidence_confidence == 0  # AI 'verified' claims count for nothing


def test_manager_prompt_contains_research_facts():
    seen = []
    class P:
        name = "fake"
        def generate(self, req, t):
            seen.append(req.instruction)
            return ProviderResponse("f", "m", json.dumps({"ratings": {k: 6 for k in CRIT}}))
    rt = ProviderRouter(providers=[P()], guard=OutboundGuard(), retries=0)
    f, _ = runner().run("budget tracker")
    run_evaluation(rt, "A budget app.", findings=f)
    assert any("matched 120 public repositories" in s for s in seen)


def test_validate_idea_rejects_incomplete_and_bad_terms():
    with pytest.raises(IdeaError):
        validate_idea({"name": "x"}, "utility")
    with pytest.raises(IdeaError):
        validate_idea(idea(complexity="huge"), "personal_organization")
    ok = validate_idea(idea(search_terms="budget, tracker!"), "personal_organization")
    assert ok["search_terms"] == "budget tracker" and ok["id"].startswith("idea-")


def test_duplicates_dropped_against_existing_and_batch():
    existing = [idea()]
    new = [idea(name="Pocket Budget Pro", desc="Track spending offline using envelopes.", problem="People overspend and do not notice."),
           idea(name="Star Map", desc="Identify constellations from the sky.", problem="Hard to name stars.")]
    kept, dropped = split_duplicates(new, existing)
    assert [k["name"] for k in kept] == ["Star Map"] and dropped[0]["similar_to"] == "Pocket Budget"


def test_parse_ideas_needs_valid_json():
    with pytest.raises(ProviderError):
        parse_ideas("nope", "utility")
    with pytest.raises(ProviderError):
        parse_ideas(json.dumps({"ideas": [{"name": "x"}]}), "utility")


def test_pipeline_end_to_end_with_fakes(tmp_path):
    batch = {"ideas": [idea(), idea(name="Star Map", desc="Identify constellations from the sky.", problem="Hard to name stars.", search_terms="star map")]}
    class P:
        name = "fake"
        def generate(self, req, t):
            if req.manager == "innovation" and "Propose" in req.instruction:
                return ProviderResponse("f", "m", json.dumps(batch))
            if req.manager == "ceo":
                return ProviderResponse("f", "m", json.dumps({"recommendation": "approve", "rationale": "fine"}))
            return ProviderResponse("f", "m", json.dumps({"ratings": {k: 7 for k in CRIT}}))
    rt = ProviderRouter(providers=[P()], guard=OutboundGuard(), retries=0)
    store = IdeaStore(tmp_path / "ideas.json")
    out = discover_and_evaluate(rt, None, runner(), store, "personal_organization", 2)
    assert len(out["results"]) == 2 and len(store.items) == 2
    rec = out["results"][0]
    assert rec["idea"]["sources"] and rec["idea"]["market_evidence"]
    assert rec["evaluation"]["status"] == "approved" and rec["evaluation"]["score"]["evidence_confidence"] > 0
    assert IdeaStore(tmp_path / "ideas.json").ideas()[0]["name"] == "Pocket Budget"
    again = generate_ideas(rt, "personal_organization", 2, store.ideas())
    assert not again[0] and len(again[1]) == 2  # same batch is now all duplicates


def test_unknown_category_rejected():
    with pytest.raises(IdeaError):
        generate_ideas(None, "weapons", 1, [])


def test_api_sources_and_validation(monkeypatch):
    from fastapi.testclient import TestClient
    from octavera import api
    c = TestClient(api.app)
    s = c.get("/api/v1/research/sources").json()
    assert "reddit" in s["unavailable"] and "github" in s["available"]
    assert c.get("/api/v1/research", params={"q": "me@x.com"}).status_code == 422
    assert c.post("/api/v1/discover", json={"category": "weapons", "count": 1}).status_code == 422
    for k in ("GEMINI_API_KEY", "GEMINI_MODEL", "OLLAMA_MODEL", "GROQ_API_KEY", "CF_API_TOKEN", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    assert c.post("/api/v1/discover", json={"category": "utility", "count": 1}).status_code == 503


def _topic_router(batch):
    class P:
        name = "fake"
        def generate(self, req, t):
            if req.manager == "innovation" and "Propose" in req.instruction:
                return ProviderResponse("f", "m", json.dumps(batch))
            if req.manager == "ceo":
                return ProviderResponse("f", "m", json.dumps({"recommendation": "approve", "rationale": "fine"}))
            return ProviderResponse("f", "m", json.dumps({"ratings": {k: 7 for k in CRIT}}))
    return ProviderRouter(providers=[P()], guard=OutboundGuard(), retries=0)


def test_free_text_topic_run(tmp_path):
    batch = {"ideas": [dict(idea(), category="productivity")]}
    rt = _topic_router(batch)
    store = IdeaStore(tmp_path / "ideas.json")
    out = discover_and_evaluate(rt, None, runner(), store, "custom", 1, topic="habit reminders for kids")
    assert out["topic"] == "habit reminders for kids"
    assert out["results"][0]["idea"]["category"] == "productivity"  # model's pick kept


def test_topic_category_falls_back_to_custom():
    batch = {"ideas": [dict(idea(), category="nonsense")]}
    ideas, _ = generate_ideas(_topic_router(batch), "custom", 1, [], topic="x")
    assert ideas[0]["category"] == "custom"


def test_topic_sanitized_and_empty_rejected():
    batch = {"ideas": [idea()]}
    ideas, _ = generate_ideas(_topic_router(batch), "custom", 1, [], topic="  a\n b\tc  ")
    assert ideas  # whitespace collapsed, still works
    with pytest.raises(IdeaError):
        generate_ideas(None, "custom", 1, [], topic="   ")


def test_api_free_text_validation(monkeypatch):
    from fastapi.testclient import TestClient
    from octavera import api
    c = TestClient(api.app)
    assert c.post("/api/v1/discover", json={"count": 1}).status_code == 422
    assert c.post("/api/v1/discover", json={"category": "weapons", "count": 1}).status_code == 422
    for k in ("GEMINI_API_KEY", "GEMINI_MODEL", "OLLAMA_MODEL", "GROQ_API_KEY", "CF_API_TOKEN", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    assert c.post("/api/v1/discover", json={"text": "kids habits", "count": 1}).status_code == 503


def test_idea_prompts_ask_for_arabic_text():
    from octavera.discovery import _INSTRUCTION, _INSTRUCTION_TOPIC
    for text in (_INSTRUCTION, _INSTRUCTION_TOPIC):
        assert "Modern Standard Arabic" in text and "search_terms" in text and "English letters only" in text
