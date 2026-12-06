import json

import pytest

from octavera.providers import (AllProvidersUnavailable, OutboundGuard, OutboundRejected, ProviderError,
                                ProviderRequest, ProviderResponse, ProviderRouter, Quota)
from octavera.providers.gemini import GeminiProvider
from octavera.providers.ollama import OllamaProvider

REQ = ProviderRequest("business", "A calculator that converts units offline", "Rate this idea.")


class Fake:
    """Test double. Lives in tests only: the app never ships fake answers."""

    def __init__(self, name, fail=0, text="ok", tokens=10):
        self.name, self.fail, self.text, self.tokens, self.calls = name, fail, text, tokens, 0

    def generate(self, request, timeout_s):
        self.calls += 1
        if self.calls <= self.fail:
            raise ProviderError("boom")
        return ProviderResponse(self.name, "m", self.text, self.tokens, 0)


def router(*providers, **kw):
    kw.setdefault("sleep", lambda s: None)
    return ProviderRouter(providers, **kw)


def test_first_provider_answers():
    a, b = Fake("a"), Fake("b")
    assert router(a, b).generate(REQ).provider == "a" and b.calls == 0


def test_retry_then_success():
    a = Fake("a", fail=1)
    assert router(a, retries=1).generate(REQ).provider == "a" and a.calls == 2


def test_fallback_when_first_keeps_failing():
    a, b = Fake("a", fail=9), Fake("b")
    assert router(a, b, retries=1).generate(REQ).provider == "b" and a.calls == 2


def test_all_unavailable_is_explicit():
    with pytest.raises(AllProvidersUnavailable) as e:
        router(Fake("a", fail=9), Fake("b", fail=9)).generate(REQ)
    assert set(e.value.failures) == {"a", "b"}


def test_empty_answer_counts_as_failure():
    with pytest.raises(AllProvidersUnavailable):
        router(Fake("a", text="  ")).generate(REQ)


def test_quota_stops_provider_and_falls_back():
    a, b = Fake("a", tokens=60), Fake("b")
    r = router(a, b, quotas={"a": Quota(max_requests=5, max_tokens=100)})
    assert r.generate(REQ).provider == "a"
    assert r.generate(REQ).provider == "a"  # 60 < 100 before the call, then 120
    assert r.generate(REQ).provider == "b"  # token quota used up
    assert a.calls == 2


def test_guard_blocks_before_any_call():
    a = Fake("a")
    for bad in ["mail me at x@y.com", "call +1 555 0100", "see https://x.y", "my api_key is abc",
                "AIzaSyA1234567890123456789012345", "/home/user/project", "", "x" * 3000]:
        with pytest.raises(OutboundRejected):
            router(a).generate(ProviderRequest("m", bad, "i"))
    assert a.calls == 0


def test_guard_blocked_terms():
    g = OutboundGuard(blocked_terms=["SecretProjectX"])
    with pytest.raises(OutboundRejected):
        g.check("an app for secretprojectx")
    g.check("an app for pharmacists")


def test_usage_log_has_sizes_not_content():
    r = router(Fake("a"))
    r.generate(REQ)
    assert r.usage_log[0]["chars_sent"] == len(REQ.idea_text)
    assert REQ.idea_text not in json.dumps(r.usage_log)


def test_gemini_adapter_parses_and_hides_key():
    seen = {}

    def transport(req, timeout):
        seen["url"], seen["key"] = req.full_url, req.headers.get("X-goog-api-key")
        seen["body"] = json.loads(req.data)
        return json.dumps({"candidates": [{"content": {"parts": [{"text": "hello"}]}}],
                           "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 4}}).encode()

    resp = GeminiProvider("SECRET", "some-model", transport).generate(REQ, 5)
    assert (resp.text, resp.input_tokens, resp.output_tokens) == ("hello", 3, 4)
    assert "SECRET" not in seen["url"] and seen["key"] == "SECRET"


def test_gemini_failure_does_not_leak_key():
    def transport(req, timeout):
        raise TimeoutError("SECRET in message")

    with pytest.raises(ProviderError) as e:
        GeminiProvider("SECRET", "m", transport).generate(REQ, 1)
    assert "SECRET" not in str(e.value)


def test_gemini_http_error_surfaces_status_not_url():
    import urllib.error

    def transport(req, timeout):
        raise urllib.error.HTTPError("https://x/?key=SECRET", 429, "Too Many", None, None)

    with pytest.raises(ProviderError) as e:
        GeminiProvider("SECRET", "m", transport).generate(REQ, 1)
    assert "HTTP 429" in str(e.value) and "SECRET" not in str(e.value)


def test_gemini_bad_shape_is_provider_error():
    with pytest.raises(ProviderError):
        GeminiProvider("k", "m", lambda r, t: b'{"nothing": 1}').generate(REQ, 1)


def test_ollama_adapter():
    out = json.dumps({"response": "hi", "prompt_eval_count": 2, "eval_count": 5}).encode()
    resp = OllamaProvider("llama", transport=lambda r, t: out).generate(REQ, 1)
    assert resp.text == "hi" and resp.output_tokens == 5


def test_adapters_require_config():
    with pytest.raises(ValueError):
        GeminiProvider("", "m")
    with pytest.raises(ValueError):
        OllamaProvider("")


# --- Per-manager provider preference (owner plan, Dec 6) ---

def test_manager_pref_tries_preferred_first():
    a, b = Fake("a"), Fake("b")
    r = router(a, b, manager_prefs={"business": "b"})
    assert r.generate(REQ).provider == "b" and a.calls == 0


def test_manager_pref_falls_back_to_shared_chain():
    a, b = Fake("a"), Fake("b", fail=9)
    r = router(a, b, manager_prefs={"business": "b"})
    assert r.generate(REQ).provider == "a" and b.calls == 2


def test_manager_pref_unknown_provider_uses_shared_order():
    a, b = Fake("a"), Fake("b")
    r = router(a, b, manager_prefs={"business": "missing"})
    assert r.generate(REQ).provider == "a" and b.calls == 0


def test_manager_pref_applies_only_to_that_manager():
    a, b = Fake("a"), Fake("b")
    r = router(a, b, manager_prefs={"cto": "b"})
    other = ProviderRequest("business", "A calculator that converts units offline", "Rate this idea.")
    assert r.generate(other).provider == "a" and b.calls == 0


def test_manager_prefs_from_env_parsing():
    from octavera.providers import manager_prefs_from_env
    assert manager_prefs_from_env({}) == {}
    assert manager_prefs_from_env({"MANAGER_PROVIDERS": ""}) == {}
    assert manager_prefs_from_env({"MANAGER_PROVIDERS": "not json"}) == {}
    assert manager_prefs_from_env({"MANAGER_PROVIDERS": '["a"]'}) == {}
    assert manager_prefs_from_env({"MANAGER_PROVIDERS": '{"cto": "groq"}'}) == {"cto": "groq"}


def test_build_router_from_env_wires_prefs():
    from octavera.providers import build_router_from_env
    env = {"GROQ_API_KEY": "k", "GROQ_MODEL": "m", "MANAGER_PROVIDERS": '{"cto": "groq"}'}
    r = build_router_from_env(env)
    assert r is not None and r.manager_prefs == {"cto": "groq"}
