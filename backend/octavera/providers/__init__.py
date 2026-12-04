from .base import (  # noqa: F401
    AllProvidersUnavailable, OutboundGuard, OutboundRejected, Provider, ProviderError,
    ProviderRequest, ProviderResponse, ProviderRouter, QuotaExceeded, Quota,
)


def build_router_from_env(env: dict[str, str] | None = None) -> ProviderRouter | None:
    """Router for live mode. Returns None when no provider is configured, so
    the API can answer 503 honestly instead of fabricating ratings.
    Keys come from the host environment only, never from the client."""
    import os

    env = env if env is not None else dict(os.environ)
    providers: list[Provider] = []
    if env.get("GEMINI_API_KEY") and env.get("GEMINI_MODEL"):
        from .gemini import GeminiProvider
        providers.append(GeminiProvider(env["GEMINI_API_KEY"], env["GEMINI_MODEL"]))
    if env.get("OLLAMA_MODEL"):
        from .ollama import OllamaProvider
        providers.append(OllamaProvider(env["OLLAMA_MODEL"], env.get("OLLAMA_BASE_URL", "http://localhost:11434")))
    if not providers:
        return None
    return ProviderRouter(providers=providers, guard=OutboundGuard())
