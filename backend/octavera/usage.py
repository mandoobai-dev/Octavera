"""Daily usage counter per provider with a proactive stop (Batch 3).

Counts every call that reached a provider, per UTC day, and skips a provider
once it is within the stop margin of its daily limit, so the chain moves on
before the provider answers 429. Only a request limit is supported (token counts are stored but not used to stop). Limits are only set where a source was read:
OpenRouter :free = 50 requests a day without credits
(https://openrouter.ai/docs/api-reference/limits). Any other limit comes from
the DAILY_LIMITS env (JSON, e.g. {"gemini":{"requests":N}}); a provider with
no limit is counted but never stopped. The day is the UTC day (assumption: the
provider's own reset time was not verified)."""
from __future__ import annotations

import json
import time

DEFAULT_LIMITS: dict[str, dict] = {"openrouter": {"requests": 50}}
DEFAULT_MARGIN = 0.1  # stop at 90 percent of the limit


def limits_from_env(env: dict[str, str]) -> tuple[dict[str, dict], float]:
    limits = {k: dict(v) for k, v in DEFAULT_LIMITS.items()}
    raw = (env.get("DAILY_LIMITS") or "").strip()
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                for k, v in data.items():
                    if isinstance(v, dict):
                        limits[str(k)] = {m: int(n) for m, n in v.items() if m == "requests" and int(n) > 0}
        except (ValueError, TypeError):
            pass
    try:
        margin = float(env.get("DAILY_STOP_MARGIN") or DEFAULT_MARGIN)
    except ValueError:
        margin = DEFAULT_MARGIN
    return limits, min(max(margin, 0.0), 0.9)


def utc_day(now: float | None = None) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now if now is not None else time.time()))


class UsageCounter:
    """Store-backed (LiveStore) when given one; in memory otherwise."""

    def __init__(self, store=None, limits: dict[str, dict] | None = None, margin: float = DEFAULT_MARGIN, now=time.time):
        self.store, self.limits, self.margin, self.now = store, limits or {}, margin, now
        self._mem: dict[tuple[str, str], list[int]] = {}

    def used(self, provider: str) -> tuple[int, int]:
        day = utc_day(self.now())
        if self.store is not None:
            try:
                return self.store.get_usage(day, provider)
            except Exception:  # the counter must never break a live run
                pass
        r = self._mem.get((day, provider), [0, 0])
        return r[0], r[1]

    def add(self, provider: str, tokens: int = 0) -> None:
        day = utc_day(self.now())
        r = self._mem.setdefault((day, provider), [0, 0])
        r[0] += 1
        r[1] += int(tokens)
        if self.store is not None:
            try:
                self.store.add_usage(day, provider, int(tokens))
            except Exception:
                pass

    def stop_reason(self, provider: str) -> str:
        """Empty when the provider may be called; else why it is skipped."""
        lim = self.limits.get(provider)
        if not lim:
            return ""
        req, tok = self.used(provider)
        cap = lim.get("requests")
        if cap and req >= int(cap * (1 - self.margin)):
            return f"daily stop: {req} of {cap} requests used today"
        return ""

    def snapshot(self, names: list[str]) -> dict:
        out = {}
        for n in names:
            req, tok = self.used(n)
            lim = self.limits.get(n) or {}
            out[n] = {"requests": req, "tokens": tok, "limit_requests": lim.get("requests"),
                      "stopped": bool(self.stop_reason(n))}
        return {"day_utc": utc_day(self.now()), "stop_margin": self.margin, "providers": out}
