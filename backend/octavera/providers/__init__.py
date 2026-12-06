from .base import (  # noqa: F401
    AllProvidersUnavailable, OutboundGuard, OutboundRejected, Provider, ProviderError,
    ProviderRequest, ProviderResponse, ProviderRouter, QuotaExceeded, Quota, RateLimited,
)
from .openai_compat import CHAIN_SPECS, OpenAICompatProvider, build_openai_compat, build_openai_compat_all  # noqa: F401


def manager_prefs_from_env(env: dict[str, str]) -> dict[str, str]:
    """MANAGER_PROVIDERS env: JSON map of manager_key -> preferred provider name
    (owner plan, Dec 6). Invalid JSON or a non-object value is ignored so a bad
    value can never break live mode; unknown provider names simply never match a
    configured provider and the shared chain runs in its usual order."""
    import json

    raw = (env.get("MANAGER_PROVIDERS") or "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items()}


def _usage(env, store):
    from ..usage import UsageCounter, limits_from_env
    limits, margin = limits_from_env(env)
    return UsageCounter(store, limits, margin)


def build_router_from_env(env: dict[str, str] | None = None, store=None) -> ProviderRouter | None:
    """Router for live mode (the 7 rating managers). Fallback chain order per
    the owner ruling (Dec 4): Gemini (GEMINI_MODEL, free Flash-Lite), then
    Groq, Cloudflare Workers AI, OpenRouter :free, NVIDIA NIM (optional), then
    local Ollama. A 429 or quota answer moves down the chain, never retries
    the same provider hot. Returns None when nothing is configured, so the
    API can answer 503 honestly instead of fabricating ratings.
    Keys come from the host environment only, never from the client."""
    import os

    env = env if env is not None else dict(os.environ)
    providers: list[Provider] = []
    if env.get("GEMINI_API_KEY") and env.get("GEMINI_MODEL"):
        from .gemini import GeminiProvider
        providers.append(GeminiProvider(env["GEMINI_API_KEY"], env["GEMINI_MODEL"]))
    for spec in CHAIN_SPECS:
        providers.extend(build_openai_compat_all(spec, env))
    if env.get("OLLAMA_MODEL"):
        from .ollama import OllamaProvider
        providers.append(OllamaProvider(env["OLLAMA_MODEL"], env.get("OLLAMA_BASE_URL", "http://localhost:11434")))
    if not providers:
        return None
    return ProviderRouter(providers=providers, guard=OutboundGuard(), manager_prefs=manager_prefs_from_env(env),
                          usage=_usage(env, store))


def build_ceo_router_from_env(env: dict[str, str] | None = None, store=None) -> ProviderRouter | None:
    """Router for the CEO decision only (owner ruling, Dec 4): a bigger Gemini
    (GEMINI_CEO_MODEL) first, then the same free chain as the raters. The CEO
    approves or rejects; it never produces criterion ratings."""
    import os

    env = env if env is not None else dict(os.environ)
    providers: list[Provider] = []
    if env.get("GEMINI_API_KEY") and env.get("GEMINI_CEO_MODEL"):
        from .gemini import GeminiProvider
        providers.append(GeminiProvider(env["GEMINI_API_KEY"], env["GEMINI_CEO_MODEL"]))
    raters = build_router_from_env(env, store)
    if raters:
        providers.extend(raters.providers)
    if not providers:
        return None
    return ProviderRouter(providers=providers, guard=OutboundGuard(), usage=_usage(env, store))
