from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol
from urllib.parse import urlsplit

USER_AGENT = "Octavera-research/0.1 (+https://github.com/mandoobai-dev/Octavera)"
CACHE_TTL_S = 24 * 3600

# Plan sec. 6 priority sources that cannot be used honestly today, with the
# reason. Shown in the UI so a missing source is never silently skipped.
UNAVAILABLE_SOURCES = {
    "google_trends": "no official public API; unofficial scraping is not allowed by its terms",
    "reddit": "API access needs an approved app and OAuth credentials; not enabled yet",
    "product_hunt": "API needs a developer token and has commercial-use limits; not enabled yet",
    "app_stores": "no free public search API; scraping store pages is not allowed",
}


class ConnectorError(RuntimeError):
    pass


@dataclass(frozen=True)
class Finding:
    connector: str
    criterion: str  # the scoring criterion this fact supports
    url: str  # the exact request URL that produced the fact
    source_domain: str
    retrieved_at: str  # ISO timestamp, UTC
    excerpt: str  # plain statement of what was observed, no extrapolation
    metrics: dict = field(default_factory=dict)

    @property
    def retrieved_on(self):
        return datetime.fromisoformat(self.retrieved_at).date()


Fetcher = Callable[[str, dict], Any]


class Connector(Protocol):
    name: str
    min_interval_s: float

    def search(self, query: str, fetch: Fetcher) -> list[Finding]: ...


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def domain_of(url: str) -> str:
    return urlsplit(url).hostname or ""


_WORD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 \-]{1,60}$")


def clean_query(q: str) -> str:
    """Generic keywords only: letters, digits, spaces; at most 5 words. Anything
    that looks like an email, URL, number sequence or path is refused (privacy)."""
    from ..providers.base import OutboundGuard

    q = " ".join(q.split())
    OutboundGuard().check(q)
    if not _WORD.match(q) or len(q.split()) > 5:
        raise ConnectorError("query must be 1-5 plain generic words")
    return q


def http_fetcher(env: dict[str, str] | None = None, timeout_s: float = 15.0) -> Fetcher:
    """Real HTTP GET returning parsed JSON. Optional GITHUB_TOKEN (free, from the
    environment only) raises the GitHub rate limit; it is sent to api.github.com only."""
    env = env or {}

    def fetch(url: str, headers: dict | None = None) -> Any:
        h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        h.update(headers or {})
        if domain_of(url) == "api.github.com" and env.get("GITHUB_TOKEN"):
            h["Authorization"] = f"Bearer {env['GITHUB_TOKEN']}"
        req = urllib.request.Request(url, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise ConnectorError(f"HTTP {e.code} from {domain_of(url)}") from None
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            raise ConnectorError(f"{domain_of(url)}: {type(e).__name__}") from None

    return fetch


@dataclass
class ResearchCache:
    """Cache of raw responses by URL, 24 h TTL. Optional JSON file persistence."""
    path: Path | None = None
    ttl_s: int = CACHE_TTL_S
    _data: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.path and Path(self.path).exists():
            try:
                self._data = json.loads(Path(self.path).read_text())
            except ValueError:
                self._data = {}

    def get(self, url: str):
        hit = self._data.get(url)
        if hit and time.time() - hit["t"] < self.ttl_s:
            return hit["v"]
        return None

    def put(self, url: str, value) -> None:
        self._data[url] = {"t": time.time(), "v": value}
        if self.path:
            Path(self.path).write_text(json.dumps(self._data))


@dataclass
class ResearchRunner:
    connectors: list
    fetch: Fetcher
    cache: ResearchCache = field(default_factory=ResearchCache)
    sleep: Callable[[float], None] = time.sleep
    _last: dict = field(default_factory=dict)

    def _cached_fetch(self, name: str, interval: float) -> Fetcher:
        def f(url: str, headers: dict | None = None):
            hit = self.cache.get(url)
            if hit is not None:
                return hit
            wait = interval - (time.time() - self._last.get(name, 0))
            if wait > 0:
                self.sleep(wait)
            try:
                v = self.fetch(url, headers or {})
            finally:
                self._last[name] = time.time()
            self.cache.put(url, v)
            return v
        return f

    def run(self, query: str) -> tuple[list[Finding], dict[str, str]]:
        """Returns (findings, errors by connector). A failing connector is
        recorded, never replaced by invented data."""
        q = clean_query(query)
        findings: list[Finding] = []
        errors: dict[str, str] = {}
        for c in self.connectors:
            try:
                findings += c.search(q, self._cached_fetch(c.name, c.min_interval_s))
            except ConnectorError as e:
                errors[c.name] = str(e)
        return findings, errors
