"""Fallback chain tests (owner ruling Dec 4): chain order from env, 429 moves
down the chain, schema-validated JSON with exactly one retry, guard applies to
every provider. Fake providers only; zero network."""
from __future__ import annotations

import io
import json
import urllib.error

import pytest

from octavera.orchestrator import run_live_scoring
from octavera.providers import (
    AllProvidersUnavailable, OutboundGuard, OutboundRejected, ProviderError,
    ProviderRequest, ProviderResponse, ProviderRouter, RateLimited,
    build_ceo_router_from_env, build_openai_compat, build_router_from_env,
)
from octavera.providers.openai_compat import CHAIN_SPECS, OpenAICompatProvider

IDEA = "A prayer times app with offline widgets."
VALID = json.dumps({
    "ratings": {k: 7 for k in (
        "problem_importance", "audience_potential", "differentiation",
        "monetization", "development_simplicity", "free_feasibility", "viral_potential",
        "scalability")},
    "evidence": [], "veto_reasons": []})


class FakeProvider:
    def __init__(self, name, script):
        self.name, self.script, self.calls = name, list(script), 0

    def generate(self, request, timeout_s):
        self.calls += 1
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return ProviderResponse(self.name, "fake-model", item, 3, 5)


def _router(*providers):
    return ProviderRouter(providers=providers, guard=OutboundGuard(), retries=0, sleep=lambda s: None)


# ------------------------------- env chain ----------------------------------

def test_chain_order_from_env():
    env = {
        "GEMINI_API_KEY": "k", "GEMINI_MODEL": "gemini-3.5-flash-lite",
        "GROQ_API_KEY": "k", "CF_ACCOUNT_ID": "acc", "CF_API_TOKEN": "k",
        "OPENROUTER_API_KEY": "k", "NVIDIA_API_KEY": "k",
    }
    router = build_router_from_env(env)
    assert [p.name for p in router.providers] == [
        "gemini", "groq", "cloudflare", "openrouter", "nvidia"]


def test_chain_skips_providers_without_keys():
    env = {"GROQ_API_KEY": "k", "NVIDIA_API_KEY": "k"}
    router = build_router_from_env(env)
    assert [p.name for p in router.providers] == ["groq", "nvidia"]


def test_cloudflare_needs_account_id():
    spec = next(s for s in CHAIN_SPECS if s["name"] == "cloudflare")
    assert build_openai_compat(spec, {"CF_API_TOKEN": "k"}) is None
    p = build_openai_compat(spec, {"CF_API_TOKEN": "k", "CF_ACCOUNT_ID": "abc"})
    assert p.base_url == "https://api.cloudflare.com/client/v4/accounts/abc/ai/v1"


def test_ceo_router_puts_bigger_gemini_first():
    env = {"GEMINI_API_KEY": "k", "GEMINI_MODEL": "gemini-3.5-flash-lite",
           "GEMINI_CEO_MODEL": "gemini-3.1-pro-preview", "GROQ_API_KEY": "k"}
    router = build_ceo_router_from_env(env)
    assert router.providers[0].model == "gemini-3.1-pro-preview"
    assert [p.name for p in router.providers] == ["gemini", "gemini", "groq"]


# --------------------------- openai-compat shape -----------------------------

def test_openai_compat_request_and_response():
    seen = {}

    def transport(req, timeout):
        seen["url"] = req.full_url
        seen["auth"] = req.headers.get("Authorization")
        seen["body"] = json.loads(req.data.decode())
        return json.dumps({"choices": [{"message": {"content": "hello"}}],
                           "usage": {"prompt_tokens": 4, "completion_tokens": 6}}).encode()

    p = OpenAICompatProvider("groq", "https://api.groq.com/openai/v1", "key-1",
                             "openai/gpt-oss-120b", transport=transport)
    resp = p.generate(ProviderRequest(manager="business", idea_text=IDEA,
                                      instruction="rate it"), 5.0)
    assert seen["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert seen["auth"] == "Bearer key-1"
    assert seen["body"]["model"] == "openai/gpt-oss-120b"
    assert seen["body"]["messages"][0]["role"] == "system"
    assert resp.text == "hello" and resp.input_tokens == 4 and resp.output_tokens == 6


def _http_error(code):
    return urllib.error.HTTPError("https://x", code, "err", {}, io.BytesIO(b"{}"))


def test_openai_compat_429_is_rate_limited():
    p = OpenAICompatProvider("groq", "https://api.groq.com/openai/v1", "k", "m",
                             transport=lambda req, t: (_ for _ in ()).throw(_http_error(429)))
    with pytest.raises(RateLimited):
        p.generate(ProviderRequest(manager="m", idea_text=IDEA, instruction="i"), 5.0)


def test_openai_compat_500_is_plain_provider_error():
    p = OpenAICompatProvider("groq", "https://api.groq.com/openai/v1", "k", "m",
                             transport=lambda req, t: (_ for _ in ()).throw(_http_error(500)))
    with pytest.raises(ProviderError) as ei:
        p.generate(ProviderRequest(manager="m", idea_text=IDEA, instruction="i"), 5.0)
    assert not isinstance(ei.value, RateLimited)


def test_openai_compat_requires_https():
    with pytest.raises(ValueError):
        OpenAICompatProvider("x", "http://insecure.example", "k", "m")


# --------------------------- 429 down the chain ------------------------------

def test_429_moves_down_chain_without_hot_retry():
    gemini = FakeProvider("gemini", [RateLimited("gemini: 429")])
    groq = FakeProvider("groq", [VALID])
    resp = _router(gemini, groq).generate(
        ProviderRequest(manager="business", idea_text=IDEA, instruction="i"))
    assert resp.provider == "groq"
    assert gemini.calls == 1  # never a hot retry on a 429
    assert groq.calls == 1


def test_all_providers_down_raises():
    router = _router(FakeProvider("gemini", [RateLimited("x")]),
                     FakeProvider("groq", [ProviderError("down")]))
    with pytest.raises(AllProvidersUnavailable):
        router.generate(ProviderRequest(manager="m", idea_text=IDEA, instruction="i"))


# ------------------------ schema validation + retry --------------------------

def test_invalid_json_retried_once_then_accepted():
    p = FakeProvider("gemini", ["not json at all", VALID])
    result, reports = run_live_scoring(_router(p), IDEA, managers=["business"])
    assert p.calls == 2
    assert reports[0].manager == "business"
    assert result.overall > 0


def test_invalid_twice_fails_and_nothing_is_fabricated():
    p = FakeProvider("gemini", ["garbage", "still garbage"])
    with pytest.raises(AllProvidersUnavailable):
        run_live_scoring(_router(p), IDEA, managers=["business"])
    assert p.calls == 2  # exactly one retry


def test_guard_rejects_personal_text_for_every_provider():
    p = FakeProvider("gemini", [VALID])
    with pytest.raises(OutboundRejected):
        _router(p).generate(ProviderRequest(
            manager="m", idea_text="call me at +962 79 000 0000", instruction="i"))
    assert p.calls == 0
