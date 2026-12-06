"""Bring-your-own-key: provider keys come from the caller, per request.

The app keeps each user's keys on the device and sends them as request headers
over HTTPS. The server builds the provider chain from those headers for that
one request and drops them afterwards: nothing is stored, logged or recorded.
The host's own provider keys are ignored unless the owner sets
OCTAVERA_SERVER_KEYS=1 (off by default), so a call without keys can never spend
anyone's quota."""
from __future__ import annotations

import os

from fastapi import Request

# header name -> env name the provider builders read
KEY_HEADERS = {
    "x-gemini-key": "GEMINI_API_KEY",
    "x-groq-key": "GROQ_API_KEY",
    "x-cloudflare-token": "CF_API_TOKEN",
    "x-cloudflare-account": "CF_ACCOUNT_ID",
    "x-openrouter-key": "OPENROUTER_API_KEY",
    "x-nvidia-key": "NVIDIA_API_KEY",
}
# non-secret settings that may come from the host (model names, limits)
CONFIG_ENV = (
    "GEMINI_MODEL", "GEMINI_CEO_MODEL", "GROQ_MODEL", "GROQ_MODELS", "CF_MODEL", "CF_MODELS",
    "OPENROUTER_MODEL", "OPENROUTER_MODELS", "NVIDIA_MODEL", "NVIDIA_MODELS",
    "MANAGER_PROVIDERS", "OCTAVERA_LIMITS",
)
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_GEMINI_CEO_MODEL = "gemini-3.1-pro-preview"


def server_keys_enabled() -> bool:
    return os.environ.get("OCTAVERA_SERVER_KEYS", "") == "1"


def request_env(request: Request) -> dict[str, str]:
    """The environment a request's providers are built from."""
    if server_keys_enabled():
        return dict(os.environ)
    env = {k: os.environ[k] for k in CONFIG_ENV if os.environ.get(k)}
    for header, name in KEY_HEADERS.items():
        value = (request.headers.get(header) or "").strip()
        if value:
            env[name] = value
    if env.get("GEMINI_API_KEY"):
        env.setdefault("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        env.setdefault("GEMINI_CEO_MODEL", DEFAULT_GEMINI_CEO_MODEL)
    return env


def usage_store(store):
    """The shared call counter belongs to the host's own keys. Per-user keys
    have their own limits, so their calls are not counted in the shared store."""
    return store if server_keys_enabled() else None


NO_KEYS_MESSAGE = ("live AI not configured, no provider key sent: open Settings in the app and add your own free key "
                   "(Gemini, Groq, Cloudflare, OpenRouter or NVIDIA)")
