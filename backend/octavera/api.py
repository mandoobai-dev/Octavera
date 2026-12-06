"""FastAPI app, Milestone 1: read-only metadata and deterministic scoring.
No AI calls, no database, no authentication yet (documented limitation in
docs/ARCHITECTURE.md; auth arrives with the database in Milestone 2)."""
from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

import os

from fastapi import FastAPI, HTTPException, Request

from . import byok

from . import __version__
from .managers import MANAGERS
from .scoring import BANDS, CRITERIA, VETO_REASONS, Evidence, ScoringError, score_idea

app = FastAPI(title="Octavera", version=__version__)

from .access import install as _install_access

_install_access(app)  # no-op until OCTAVERA_API_KEY is set


class EvidenceIn(BaseModel):
    criterion: str
    kind: Literal["verified", "assumption"]
    source_domain: str = ""
    url: str = ""
    retrieved_on: date | None = None
    excerpt: str = ""


class ScoreIn(BaseModel):
    manager_ratings: dict[str, dict[str, float]] = Field(min_length=1)
    evidence: list[EvidenceIn] = []
    veto_reasons: list[str] = []


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/api/v1/criteria")
def criteria() -> list[dict]:
    return [{"key": k, "weight": w} for k, w in CRITERIA]


@app.get("/api/v1/managers")
def managers() -> list[dict]:
    return [m.__dict__ for m in MANAGERS]


@app.post("/api/v1/score")
def score(body: ScoreIn) -> dict:
    try:
        r = score_idea(body.manager_ratings, [Evidence(**e.model_dump()) for e in body.evidence], body.veto_reasons)
    except ScoringError as e:
        raise HTTPException(status_code=422, detail=str(e)) from None
    return {
        "overall": r.overall, "band": r.band, "band_label": BANDS[r.band],
        "points": r.points, "combined_ratings": r.combined_ratings,
        "evidence_confidence": r.evidence_confidence, "veto_reasons": list(r.veto_reasons),
        "strengths": list(r.strengths), "weaknesses": list(r.weaknesses), "notes": list(r.notes),
        "veto_reason_options": list(VETO_REASONS),
    }


class LiveScoreIn(BaseModel):
    idea_text: str = Field(min_length=3, max_length=2000)  # generic idea text only


@app.post("/api/v1/score/live", status_code=200)
def score_live(body: LiveScoreIn, request: Request) -> dict:
    """Live mode: the 7 rating managers produce ratings through the configured
    providers; deterministic code computes the score. 503 when no provider is
    configured (no key) or all fail - never a fabricated answer."""
    from .orchestrator import run_live_scoring
    from .providers import AllProvidersUnavailable, build_router_from_env

    router = build_router_from_env(byok.request_env(request), byok.usage_store(_safe_store()))
    if router is None:
        raise HTTPException(status_code=503, detail=byok.NO_KEYS_MESSAGE)
    try:
        result, reports = run_live_scoring(router, body.idea_text)
    except AllProvidersUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e)) from None
    return {
        "overall": result.overall, "band": result.band, "band_label": BANDS[result.band],
        "points": result.points, "combined_ratings": result.combined_ratings,
        "evidence_confidence": result.evidence_confidence, "veto_reasons": list(result.veto_reasons),
        "strengths": list(result.strengths), "weaknesses": list(result.weaknesses),
        "manager_reports": [{"manager": r.manager, "ratings": dict(r.ratings),
                             "veto_reasons": list(r.veto_reasons)} for r in reports],
        "usage": router.usage_log,
    }


@app.post("/api/v1/evaluate", status_code=200)
def evaluate(body: LiveScoreIn, request: Request) -> dict:
    """M2: full collaboration run (7 managers, disagreement check, CEO decision).
    503 when no provider is configured; blocked/pending states are reported, never faked."""
    from .collaboration import run_evaluation, state_to_dict
    from .providers import build_router_from_env

    router = build_router_from_env(byok.request_env(request), byok.usage_store(_safe_store()))
    if router is None:
        raise HTTPException(status_code=503, detail=byok.NO_KEYS_MESSAGE)
    from .providers import build_ceo_router_from_env
    ceo_router = build_ceo_router_from_env(byok.request_env(request), byok.usage_store(_safe_store()))
    out = state_to_dict(run_evaluation(router, body.idea_text, ceo_router))
    out["usage"] = router.usage_log + (ceo_router.usage_log if ceo_router else [])
    _record_run("evaluate", body.idea_text, [out], out["usage"])
    return out


@app.get("/api/v1/research/sources")
def research_sources() -> dict:
    from .research import ALL_CONNECTORS, UNAVAILABLE_SOURCES
    return {"enabled_by_default": ["github", "pubdev", "npm", "stackoverflow"],
            "available": sorted(ALL_CONNECTORS), "unavailable": UNAVAILABLE_SOURCES}


@app.get("/api/v1/research")
def research(q: str) -> dict:
    """Real public-source research for generic keywords. No AI. Every finding
    has its URL and retrieval time; failing sources are listed in errors."""
    from .research import ConnectorError, ResearchRunner, default_connectors, http_fetcher
    try:
        findings, errors = ResearchRunner(default_connectors(), http_fetcher(dict(os.environ) if byok.server_keys_enabled() else {})).run(q)
    except (ConnectorError, ValueError) as e:
        raise HTTPException(status_code=422, detail=str(e)) from None
    return {"query": q, "findings": [f.__dict__ for f in findings], "errors": errors}


class DiscoverIn(BaseModel):
    category: str | None = None
    count: int = Field(default=3, ge=1, le=5)
    text: str | None = Field(default=None, max_length=200)


@app.post("/api/v1/discover", status_code=200)
def discover(body: DiscoverIn, request: Request) -> dict:
    """M3: Innovation manager proposes ideas, code researches and the 8 managers
    evaluate each. 503 without provider keys."""
    from .discovery import CATEGORIES, IdeaStore
    from .pipeline import discover_and_evaluate
    from .providers import AllProvidersUnavailable, build_ceo_router_from_env, build_router_from_env
    from .research import ResearchRunner, default_connectors, http_fetcher
    topic = " ".join((body.text or "").split()) or None
    if topic is None and body.category not in CATEGORIES:
        raise HTTPException(status_code=422, detail=f"category must be one of {list(CATEGORIES)}, or pass text")
    category = body.category if topic is None else (body.category if body.category in CATEGORIES else "custom")
    router = build_router_from_env(byok.request_env(request), byok.usage_store(_safe_store()))
    if router is None:
        raise HTTPException(status_code=503, detail=byok.NO_KEYS_MESSAGE)
    runner = ResearchRunner(default_connectors(), http_fetcher(dict(os.environ) if byok.server_keys_enabled() else {}))
    store = IdeaStore(os.environ.get("OCTAVERA_IDEA_STORE", "ideas.json"))
    try:  # the durable store survives a redeploy; the JSON file does not
        known = {i["name"] for i in store.ideas()}
        for idea in _live_store().known_names_and_ideas():
            if idea["name"] not in known:
                store.items.append({"idea": idea})
    except Exception:  # noqa: BLE001
        pass
    ceo = build_ceo_router_from_env(byok.request_env(request), byok.usage_store(_safe_store()))
    try:
        out = discover_and_evaluate(router, ceo, runner, store, category, body.count, topic=topic)
    except AllProvidersUnavailable as e:
        _record_run("discover", topic or category, [], router.usage_log + (ceo.usage_log if ceo else []), error=str(e)[:500])
        raise HTTPException(status_code=503, detail=str(e)) from None
    _record_run("discover", topic or category, [r.get("evaluation") or {} for r in out.get("results", [])],
                router.usage_log + (ceo.usage_log if ceo else []))
    rejected = out.pop("rejected_records", [])
    try:  # persistence must never break a successful discovery
        _live_store().save_results(category, out.get("results", []))
        _live_store().save_rejected(rejected)
    except Exception:  # noqa: BLE001
        pass
    return out


# ---- durable ideas and dashboard stats (SQLite via livestore) ----

_LIVE: dict = {}


def _live_store():
    """One LiveStore per backend setting (schema is created once, not per request)."""
    from .livestore import LiveStore, backend_from_env
    path = os.path.join(os.environ.get("OCTAVERA_DATA_DIR", "data"), "octavera.db")
    key = (path, os.environ.get("CF_D1_DATABASE_ID", ""), bool(os.environ.get("CF_D1_TOKEN")))
    if key not in _LIVE:
        _LIVE[key] = LiveStore(backend_from_env(path))
    return _LIVE[key]


def _safe_store():
    """The store for the usage counter, or None when it cannot open (a run must not fail for the counter)."""
    try:
        return _live_store()
    except Exception:
        return None


def _record_run(kind: str, subject: str, evaluations: list[dict], usage: list[dict], error: str | None = None) -> None:
    """Persist an honest manager-run record. Recording must never break a run."""
    try:
        from .runs import build_run
        _live_store().save_run(build_run(kind, subject, evaluations, usage, error))
    except Exception:  # noqa: BLE001
        pass


@app.get("/api/v1/scoring/definitions")
def scoring_definitions() -> dict:
    """What a rating of 3, 5 and 8 means for each criterion (shown to the managers too)."""
    from .rubric import definitions
    return definitions()


@app.get("/api/v1/ideas/rejected")
def ideas_rejected(limit: int = 50) -> dict:
    """Ideas dropped as duplicates, with the reason and the idea each one matched."""
    rows = _live_store().list_rejected(limit=limit)
    return {"rejected": rows, "count": len(rows)}


@app.get("/api/v1/providers/usage")
def providers_usage(request: Request) -> dict:
    """Calls counted today (UTC) per provider, the limit where one is known, and whether the provider is stopped."""
    from .registry import build_registry
    from .usage import UsageCounter, limits_from_env
    env = byok.request_env(request)
    limits, margin = limits_from_env(env)
    names = [p["provider"] for p in build_registry(env)["providers"]]
    return UsageCounter(byok.usage_store(_live_store()), limits, margin).snapshot(names)


@app.get("/api/v1/providers/registry")
def providers_registry(request: Request) -> dict:
    """Providers, configured or not, active models, known models and the privacy line per provider."""
    from .registry import build_registry
    return build_registry(byok.request_env(request))


@app.get("/api/v1/runs")
def runs(limit: int = 10) -> dict:
    """Recent manager runs (newest first): per manager status, provider, model, tokens, time, error."""
    rows = _live_store().list_runs(limit=limit)
    return {"runs": rows, "count": len(rows)}


@app.get("/api/v1/runs/latest")
def runs_latest() -> dict:
    rows = _live_store().list_runs(limit=1)
    if not rows:
        raise HTTPException(status_code=404, detail="no runs yet")
    return rows[0]


@app.get("/api/v1/ideas")
def ideas(limit: int = 50, status: str | None = None) -> dict:
    """Saved ideas with their full evaluation, best score first. Same shape as
    the discovery result, so the app reads it with the code it already has."""
    rows = _live_store().list_ideas(limit=limit, status=status)
    return {"results": rows, "count": len(rows)}


@app.get("/api/v1/stats")
def stats() -> dict:
    """Dashboard numbers computed from stored ideas and the real build history."""
    try:
        builds = _builds()._load()
    except Exception:  # noqa: BLE001
        builds = []
    return _live_store().stats(builds)


# ---- M6: versions and downloads (files live under OCTAVERA_DATA_DIR/projects) ----

def _version_store():
    from .versions import VersionStore
    return VersionStore(os.path.join(os.environ.get("OCTAVERA_DATA_DIR", "data"), "projects"))


@app.get("/api/v1/projects/{project_id}/versions")
def project_versions(project_id: str) -> dict:
    from .versions import VersionError
    try:
        return {"project_id": project_id, "versions": _version_store().list(project_id)}
    except VersionError as e:
        raise HTTPException(status_code=422, detail=str(e)) from None


@app.get("/api/v1/projects/{project_id}/versions/{version}/download/{kind}")
def project_download(project_id: str, version: str, kind: str):
    """Serve the stored APK, source ZIP or build report after re-checking its SHA-256.
    The checksum is also returned in the X-Octavera-SHA256 header."""
    from fastapi.responses import FileResponse
    from .versions import VersionError
    try:
        path, info = _version_store().file_path(project_id, version, kind)
    except VersionError as e:
        raise HTTPException(status_code=404 if "not found" in str(e) or "no " in str(e) else 422, detail=str(e)) from None
    return FileResponse(path, filename=info["name"], headers={"X-Octavera-SHA256": info["sha256"]})


# ---- M8: real Start build (GitHub Actions dispatch via OCTAVERA_GH_TOKEN) ----

class BuildStartIn(BaseModel):
    idea: dict | None = None
    idea_file: str | None = None
    improve: bool = False


def _builds():
    from .github_builds import GitHubBuilds
    return GitHubBuilds(
        token=os.environ.get("OCTAVERA_GH_TOKEN", ""),
        store=os.path.join(os.environ.get("OCTAVERA_DATA_DIR", "data"), "builds.json"),
        mirror=_live_store(),
    )


def _build_error(e: Exception) -> HTTPException:
    from .github_builds import BuildBusy, BuildNotConfigured, BuildNotFound
    if isinstance(e, BuildNotConfigured):
        return HTTPException(status_code=503, detail=str(e))
    if isinstance(e, BuildBusy):
        return HTTPException(status_code=409, detail={"message": str(e), "active": e.active})
    if isinstance(e, BuildNotFound):
        return HTTPException(status_code=404, detail=str(e))
    return HTTPException(status_code=502, detail=str(e))


@app.post("/api/v1/builds", status_code=200)
def build_start(body: BuildStartIn, request: Request) -> dict:
    """Start a real APK build of an idea on GitHub Actions. One at a time.
    Builds run on the owner's GitHub account with the owner's keys, so they are
    off unless the owner turns on OCTAVERA_SERVER_KEYS=1 (a user key is never
    passed to a workflow: workflow inputs are visible in public logs)."""
    if not byok.server_keys_enabled():
        raise HTTPException(status_code=403, detail="builds run on the owner's account and are off in bring-your-own-key mode; self-host Octavera to build with your own keys")
    try:
        return _builds().start(idea=body.idea, idea_file=body.idea_file, improve=body.improve)
    except Exception as e:
        raise _build_error(e) from None


@app.get("/api/v1/builds")
def build_list(limit: int = 50) -> dict:
    """All stored builds, newest first. The app's Apps, Progress and History
    screens read this instead of bundled sample files."""
    try:
        rows = _builds().list_public(limit=limit)
    except Exception as e:
        raise _build_error(e) from None
    return {"builds": rows, "count": len(rows)}


@app.get("/api/v1/builds/latest")
def build_latest() -> dict:
    try:
        return _builds().latest()
    except Exception as e:
        raise _build_error(e) from None


@app.get("/api/v1/builds/{build_id}")
def build_status(build_id: str) -> dict:
    try:
        return _builds().status(build_id)
    except Exception as e:
        raise _build_error(e) from None


@app.get("/api/v1/builds/{build_id}/apk")
def build_apk(build_id: str):
    """Stream the finished build's APK, with its SHA-256 in a header."""
    from fastapi.responses import Response
    try:
        apk, name, sha = _builds().apk(build_id)
    except Exception as e:
        raise _build_error(e) from None
    return Response(content=apk, media_type="application/vnd.android.package-archive",
                    headers={"Content-Disposition": f'attachment; filename="{name}"',
                             "X-Octavera-SHA256": sha})
