"""OpenAI-compatible chat adapter shared by the fallback-chain providers
(owner ruling, Dec 4): Groq, Cloudflare Workers AI, OpenRouter (:free models)
and NVIDIA NIM all speak the same /chat/completions shape. One adapter,
different base URL, key and model per provider.

Request shape verified against the public OpenAI-compatible spec; per-provider
endpoints are constants below. Keys come from the environment only. A 429
(answer or quota) raises RateLimited so the router moves down the chain.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

from .base import ProviderError, ProviderRequest, ProviderResponse, RateLimited

Transport = Callable[[urllib.request.Request, float], bytes]


def _urlopen(req: urllib.request.Request, timeout: float) -> bytes:
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https hosts)
        return r.read()


class OpenAICompatProvider:
    """One provider on an OpenAI-compatible /chat/completions endpoint."""

    def __init__(self, name: str, base_url: str, api_key: str, model: str,
                 transport: Transport = _urlopen, extra_headers: dict[str, str] | None = None):
        if not (name and base_url and api_key and model):
            raise ValueError("name, base_url, api_key and model are required")
        if not base_url.startswith("https://"):
            raise ValueError("base_url must be https")
        self.name, self.base_url, self.model = name, base_url.rstrip("/"), model
        self._key, self._transport = api_key, transport
        self._extra = dict(extra_headers or {})

    def generate(self, request: ProviderRequest, timeout_s: float) -> ProviderResponse:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": request.instruction},
                {"role": "user", "content": request.idea_text},
            ],
            "max_tokens": request.max_output_tokens,
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode(), method="POST",
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self._key}", **self._extra})
        try:
            data = json.loads(self._transport(req, timeout_s))
            text = data["choices"][0]["message"].get("content") or ""
            usage = data.get("usage", {})
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise RateLimited(f"{self.name}: 429") from None
            raise ProviderError(f"{self.name}: HTTP {e.code}") from None  # never echo the key
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as e:
            raise ProviderError(f"{self.name} failed: {type(e).__name__}") from None
        return ProviderResponse(self.name, self.model, text,
                                int(usage.get("prompt_tokens", 0)),
                                int(usage.get("completion_tokens", 0)))


# Chain order and defaults per the owner ruling (Dec 4). Each entry is used
# only when its env keys are present; the defaults are free-tier models.
CHAIN_SPECS = (
    {"name": "groq", "base_url": "https://api.groq.com/openai/v1",
     "key_env": "GROQ_API_KEY", "model_env": "GROQ_MODEL",
     "default_model": "openai/gpt-oss-120b"},
    {"name": "cloudflare", "base_url": None,  # built from CF_ACCOUNT_ID
     "key_env": "CF_API_TOKEN", "model_env": "CF_MODEL",
     "default_model": "@cf/meta/llama-3.3-70b-instruct-fp8-fast"},
    {"name": "openrouter", "base_url": "https://openrouter.ai/api/v1",
     "key_env": "OPENROUTER_API_KEY", "model_env": "OPENROUTER_MODEL",
     "default_model": "meta-llama/llama-3.3-70b-instruct:free"},
    {"name": "nvidia", "base_url": "https://integrate.api.nvidia.com/v1",
     "key_env": "NVIDIA_API_KEY", "model_env": "NVIDIA_MODEL",
     "default_model": "meta/llama-3.3-70b-instruct"},
)


def build_openai_compat(spec: dict, env: dict[str, str]) -> OpenAICompatProvider | None:
    """Build one chain provider from env, or None when its key is absent."""
    key = env.get(spec["key_env"])
    if not key:
        return None
    base_url = spec["base_url"]
    if spec["name"] == "cloudflare":
        account = env.get("CF_ACCOUNT_ID")
        if not account:
            return None
        base_url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1"
    return OpenAICompatProvider(spec["name"], base_url, key,
                                env.get(spec["model_env"]) or spec["default_model"])


def build_openai_compat_all(spec: dict, env: dict[str, str]) -> list[OpenAICompatProvider]:
    """The provider's main model plus optional extra free models from env
    (<MODEL_ENV>S, comma separated, e.g. OPENROUTER_MODELS). The extras sit
    right behind the main model, so when one model fails the next free model at
    the same provider is tried before the router moves to another provider."""
    main = build_openai_compat(spec, env)
    if not main:
        return []
    out = [main]
    seen = {main.model}
    for m in (env.get(spec["model_env"] + "S") or "").split(","):
        m = m.strip()
        if m and m not in seen:
            seen.add(m)
            out.append(OpenAICompatProvider(spec["name"], main.base_url, env[spec["key_env"]], m))
    return out
