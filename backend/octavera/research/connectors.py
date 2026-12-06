"""Free, keyless public connectors. Each states only what the response shows."""
from __future__ import annotations

from urllib.parse import quote

from .base import ConnectorError, Finding, Fetcher, domain_of, now_iso


def _f(connector: str, criterion: str, url: str, excerpt: str, **metrics) -> Finding:
    return Finding(connector, criterion, url, domain_of(url), now_iso(), excerpt, metrics)


class GitHubConnector:
    """Open-source alternatives: repository count and the most-starred matches."""
    name = "github"
    min_interval_s = 6.5  # unauthenticated search limit is 10 requests/minute

    def search(self, query: str, fetch: Fetcher) -> list[Finding]:
        url = f"https://api.github.com/search/repositories?q={quote(query)}&sort=stars&order=desc&per_page=3"
        d = fetch(url, {"Accept": "application/vnd.github+json"})
        if not isinstance(d, dict) or "total_count" not in d:
            raise ConnectorError("unexpected GitHub response")
        top = [(i["full_name"], i["stargazers_count"]) for i in d.get("items", [])[:3]]
        txt = f"GitHub repository search for '{query}' matched {d['total_count']} public repositories"
        if top:
            txt += "; most starred: " + ", ".join(f"{n} ({s} stars)" for n, s in top)
        txt += ". This shows existing open-source work, not user demand."
        return [_f(self.name, "differentiation", url, txt, total=d["total_count"], top=top)]


class PubDevConnector:
    """Flutter packages that could be reused (development simplicity)."""
    name = "pubdev"
    min_interval_s = 1.0

    def search(self, query: str, fetch: Fetcher) -> list[Finding]:
        url = f"https://pub.dev/api/search?q={quote(query)}"
        d = fetch(url)
        pk = [p["package"] for p in d.get("packages", []) if "package" in p] if isinstance(d, dict) else None
        if pk is None:
            raise ConnectorError("unexpected pub.dev response")
        txt = (f"pub.dev package search for '{query}' returned {len(pk)} packages on its first page"
               + (f" (first: {', '.join(pk[:3])})" if pk else "")
               + ". It shows reusable Flutter packages exist, not their quality.")
        return [_f(self.name, "development_simplicity", url, txt, first_page=len(pk), names=pk[:3])]


class NpmConnector:
    """Libraries that could be reused; also competitor-adjacent tools."""
    name = "npm"
    min_interval_s = 1.0

    def search(self, query: str, fetch: Fetcher) -> list[Finding]:
        url = f"https://registry.npmjs.org/-/v1/search?text={quote(query)}&size=5"
        d = fetch(url)
        if not isinstance(d, dict) or "total" not in d:
            raise ConnectorError("unexpected npm response")
        objs = d.get("objects", [])
        top = [(o["package"]["name"], (o.get("downloads") or {}).get("weekly")) for o in objs[:3]]
        txt = f"npm registry search for '{query}' matched {d['total']} packages"
        if top:
            txt += "; top results: " + ", ".join(f"{n} ({w if w is not None else 'n/a'} weekly downloads)" for n, w in top)
        txt += ". It shows reusable libraries exist, not end-user demand."
        return [_f(self.name, "development_simplicity", url, txt, total=d["total"], top=top)]


class StackOverflowConnector:
    """Developer interest: how many public questions mention the topic."""
    name = "stackoverflow"
    min_interval_s = 1.5

    def search(self, query: str, fetch: Fetcher) -> list[Finding]:
        url = (f"https://api.stackexchange.com/2.3/search/advanced?q={quote(query)}"
               "&site=stackoverflow&filter=total")
        d = fetch(url)
        if not isinstance(d, dict) or "total" not in d:
            raise ConnectorError("unexpected Stack Exchange response")
        txt = (f"Stack Overflow has {d['total']} public questions matching '{query}'. "
               "This measures developer questions, not user demand for an app.")
        return [_f(self.name, "problem_importance", url, txt, total=d["total"])]


class HuggingFaceConnector:
    """Free open models/datasets that make an AI feature feasible at no cost."""
    name = "huggingface"
    min_interval_s = 1.0

    def search(self, query: str, fetch: Fetcher) -> list[Finding]:
        url = f"https://huggingface.co/api/models?search={quote(query)}&sort=downloads&limit=3"
        d = fetch(url)
        if not isinstance(d, list):
            raise ConnectorError("unexpected Hugging Face response")
        top = [(m.get("id"), m.get("downloads")) for m in d[:3]]
        txt = (f"Hugging Face model search for '{query}' returned {len(d)} models on the first page"
               + (": " + ", ".join(f"{n} ({dl} downloads)" for n, dl in top) if top else "")
               + ". Licenses were not checked; check before commercial use.")
        return [_f(self.name, "free_feasibility", url, txt, first_page=len(d), top=top)]


ALL_CONNECTORS = {c.name: c for c in (GitHubConnector, PubDevConnector, NpmConnector,
                                       StackOverflowConnector, HuggingFaceConnector)}


def default_connectors(enabled: list[str] | None = None) -> list:
    names = enabled if enabled is not None else ["github", "pubdev", "npm", "stackoverflow"]
    unknown = [n for n in names if n not in ALL_CONNECTORS]
    if unknown:
        raise ValueError(f"unknown connectors: {unknown}")
    return [ALL_CONNECTORS[n]() for n in names]
