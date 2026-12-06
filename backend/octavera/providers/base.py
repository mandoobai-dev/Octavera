"""Provider abstraction (docs/MASTER_SPEC_EN.md sec. 7).

- one interface, several providers, automatic fallback in a configured order
- request and token quotas, retries with timeouts
- a clear AllProvidersUnavailable error, never a fake answer
- OutboundGuard: only generic idea text may leave the system (owner's rule:
  no personal data, identity, project code or secrets sent to any provider)
Keys live in backend environment variables only, never in client code.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol, Sequence


class ProviderError(RuntimeError):
    """A provider failed (network, quota at provider, bad answer)."""


class QuotaExceeded(ProviderError):
    pass


class RateLimited(ProviderError):
    """The provider answered 429 (rate or quota). Move down the chain; retrying
    the same provider immediately is what gets accounts flagged."""


class OutboundRejected(ValueError):
    """The text is not allowed to leave the system."""


class AllProvidersUnavailable(RuntimeError):
    def __init__(self, failures: dict[str, str]):
        self.failures = failures
        super().__init__("all providers unavailable: " + "; ".join(f"{k}: {v}" for k, v in failures.items()))


@dataclass(frozen=True)
class ProviderRequest:
    manager: str
    idea_text: str  # generic idea text only
    instruction: str  # fixed instruction written by us, not user data
    max_output_tokens: int = 1024


@dataclass(frozen=True)
class ProviderResponse:
    provider: str
    model: str
    text: str
    input_tokens: int = 0
    output_tokens: int = 0


class Provider(Protocol):
    name: str

    def generate(self, request: ProviderRequest, timeout_s: float) -> ProviderResponse: ...


# ---------------------------- outbound guard -------------------------------

_PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "phone": re.compile(r"(?<!\d)\+?\d[\d\s().-]{7,}\d"),
    "url": re.compile(r"https?://", re.I),
    "secret_like": re.compile(r"(?i)\b(api[_-]?key|secret|password|token|bearer|sk-[A-Za-z0-9]{8,}|AIza[0-9A-Za-z_-]{20,})\b"),
    "path": re.compile(r"(/home/|/Users/|[A-Za-z]:\\\\)"),
}


class OutboundGuard:
    """Rejects text that looks personal, secret or like project internals."""

    def __init__(self, max_chars: int = 2000, blocked_terms: Sequence[str] = ()):
        self.max_chars = max_chars
        self.blocked_terms = tuple(t.lower() for t in blocked_terms if t)

    def check(self, text: str) -> None:
        if not text or not text.strip():
            raise OutboundRejected("empty text")
        if len(text) > self.max_chars:
            raise OutboundRejected("text too long")
        for label, pat in _PATTERNS.items():
            if pat.search(text):
                raise OutboundRejected(f"text contains something that looks like: {label}")
        low = text.lower()
        for t in self.blocked_terms:
            if t in low:
                raise OutboundRejected("text contains a blocked term")


# -------------------------------- quotas ------------------------------------

@dataclass
class Quota:
    max_requests: int
    max_tokens: int
    requests: int = 0
    tokens: int = 0

    def check(self) -> None:
        if self.requests >= self.max_requests:
            raise QuotaExceeded("request quota used up")
        if self.tokens >= self.max_tokens:
            raise QuotaExceeded("token quota used up")

    def add(self, tokens: int) -> None:
        self.requests += 1
        self.tokens += tokens


@dataclass
class ProviderRouter:
    providers: Sequence[Provider]
    quotas: dict[str, Quota] = field(default_factory=dict)
    guard: OutboundGuard = field(default_factory=OutboundGuard)
    retries: int = 1
    timeout_s: float = 30.0
    sleep: Callable[[float], None] = time.sleep
    backoff_s: float = 0.5
    usage_log: list[dict] = field(default_factory=list)
    # manager_key -> preferred provider name (owner plan, Dec 6). The preferred
    # provider is tried first for that manager; the rest of the shared chain
    # follows in its usual order, so a missing key or a 429 falls back silently.
    manager_prefs: dict[str, str] = field(default_factory=dict)
    # Optional usage.UsageCounter: counts calls per provider per day and skips a
    # provider before its daily limit (proactive stop), never after the 429.
    usage: object = None

    def _ordered(self, manager: str) -> list[Provider]:
        pref = self.manager_prefs.get(manager)
        if not pref:
            return list(self.providers)
        preferred = [p for p in self.providers if p.name == pref]
        if not preferred:  # preferred provider not configured: shared order
            return list(self.providers)
        return preferred + [p for p in self.providers if p.name != pref]

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        self.guard.check(request.idea_text)  # before anything leaves
        failures: dict[str, str] = {}
        for p in self._ordered(request.manager):
            label = f"{p.name}:{getattr(p, 'model', '')}" if getattr(p, "model", "") else p.name
            quota = self.quotas.get(p.name)
            if self.usage is not None:
                why = self.usage.stop_reason(p.name)
                if why:
                    failures[label] = why
                    continue
            attempts = self.retries + 1
            for attempt in range(attempts):
                try:
                    if quota:
                        quota.check()
                    t0 = time.monotonic()
                    if self.usage is not None:
                        self.usage.add(p.name)  # counts the call, success or not
                    resp = p.generate(request, self.timeout_s)
                    if not resp.text.strip():
                        raise ProviderError("empty answer")
                    if quota:
                        quota.add(resp.input_tokens + resp.output_tokens)
                    # What was sent is logged by size and manager, not by content.
                    self.usage_log.append({"provider": p.name, "manager": request.manager,
                                           "chars_sent": len(request.idea_text),
                                           "tokens": resp.input_tokens + resp.output_tokens,
                                           "model": resp.model, "ms": int((time.monotonic() - t0) * 1000),
                                           "fell_back_from": list(failures)})
                    return resp
                except (QuotaExceeded, RateLimited) as e:
                    failures[label] = str(e)
                    break  # no point retrying a quota or a 429: move down the chain
                except ProviderError as e:
                    failures[label] = str(e)
                    if attempt + 1 < attempts:
                        self.sleep(self.backoff_s * (2 ** attempt))
        raise AllProvidersUnavailable(failures)
