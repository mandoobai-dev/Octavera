"""M8: start and track generated-app builds on GitHub Actions.

The backend talks to GitHub with one fine-grained token from the
OCTAVERA_GH_TOKEN env var (Actions read/write on the Octavera repo only,
entered by the owner in the host's environment; never committed, never in
the app). The token can start builds and read their status and artifacts;
it cannot read or change code.

Design rules:
- One build at a time (free CI minutes and clarity).
- GitHub owns the build state. The local JSON store only remembers which
  run we dispatched, so a host restart loses nothing: status is always
  re-read from GitHub.
- stdlib only, like the rest of the backend.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

WORKFLOW = "build-generated.yml"
STAGES = ("queued", "generating", "building", "done", "failed")
ACTIVE = ("queued", "generating", "building")
MAX_IDEA_BYTES = 20000
REQUIRED_IDEA_KEYS = ("name", "description", "problem", "audience", "features", "search_terms")
_IDEA_FILE = re.compile(r"^[a-z0-9_]+\.json$")


class BuildError(Exception):
    """Unexpected GitHub or validation problem."""


class BuildNotConfigured(BuildError):
    """No token, or GitHub rejected it."""


class BuildBusy(BuildError):
    def __init__(self, active: dict):
        super().__init__("a build is already running")
        self.active = active


class BuildNotFound(BuildError):
    pass


def validate_idea(idea: object) -> dict:
    if not isinstance(idea, dict):
        raise BuildError("idea must be an object")
    missing = [k for k in REQUIRED_IDEA_KEYS if k not in idea]
    if missing:
        raise BuildError(f"idea is missing keys: {', '.join(missing)}")
    if not isinstance(idea["name"], str) or not idea["name"].strip():
        raise BuildError("idea.name must be a non-empty string")
    if not isinstance(idea["features"], list) or not all(isinstance(f, str) for f in idea["features"]):
        raise BuildError("idea.features must be a list of strings")
    raw = json.dumps(idea, ensure_ascii=False).encode("utf-8")
    if len(raw) > MAX_IDEA_BYTES:
        raise BuildError("idea is too large")
    return idea


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not auto-follow redirects: urllib would copy the Authorization
    header onto the signed CDN URL and the CDN answers 401 (the download
    bug from the Focus Sprints build)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _default_fetcher(method: str, url: str, headers: dict, body: bytes | None,
                     opener=None) -> tuple[int, bytes]:
    """urllib fetcher. Sends Authorization only to api.github.com; artifact
    downloads redirect to a signed CDN URL which must not see the token.
    Redirects are followed manually so the header is really stripped."""
    open_ = (opener or _opener).open
    current, hops = url, 0
    while True:
        h = dict(headers)
        if not current.startswith("https://api.github.com/"):
            h.pop("Authorization", None)
        req = urllib.request.Request(current, data=body, headers=h, method=method)
        try:
            with open_(req, timeout=60) as res:
                return res.status, res.read()
        except urllib.error.HTTPError as e:
            if e.status in (301, 302, 303, 307, 308) and hops < 5:
                current, hops = e.headers["Location"], hops + 1
                continue
            return e.status, e.read()


def _now() -> float:
    return time.time()


class GitHubBuilds:
    def __init__(self, repo: str = "mandoobai-dev/Octavera", workflow: str = WORKFLOW,
                 token: str = "", store: str | Path = "data/builds.json",
                 fetcher=None, now=_now, mirror=None):
        self.mirror = mirror  # durable copy of build records (LiveStore: SQLite or D1); optional
        self.repo, self.workflow = repo, workflow
        self.token = token
        self.store = Path(store)
        self.fetcher = fetcher or _default_fetcher
        self.now = now

    # ---- GitHub plumbing ----

    def _api(self, method: str, path: str, payload: dict | None = None) -> tuple[int, object]:
        if not self.token:
            raise BuildNotConfigured("build service not configured: OCTAVERA_GH_TOKEN is not set")
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        status, data = self.fetcher(method, f"https://api.github.com/repos/{self.repo}{path}", {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }, body)
        if status in (401, 403):
            raise BuildNotConfigured(f"GitHub rejected the build token (HTTP {status})")
        try:
            return status, json.loads(data) if data else None
        except json.JSONDecodeError:
            return status, None

    # ---- store ----

    def _load(self) -> list[dict]:
        if self.store.is_file():
            try:
                return json.loads(self.store.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return []
        # No local file (a free host wipes it on redeploy): restore from the durable copy.
        if self.mirror is not None:
            try:
                builds = self.mirror.list_builds()
            except Exception:  # noqa: BLE001 - a broken mirror must not break builds
                builds = []
            if builds:
                self._save(builds)
            return builds
        return []

    def _save(self, builds: list[dict]) -> None:
        self.store.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.store.with_suffix(".tmp")
        tmp.write_text(json.dumps(builds, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.store)

    def _get(self, build_id: str) -> dict:
        for b in self._load():
            if b["id"] == build_id:
                return b
        raise BuildNotFound(f"no such build: {build_id}")

    def _put(self, rec: dict) -> None:
        builds = [b for b in self._load() if b["id"] != rec["id"]]
        builds.append(rec)
        self._save(builds)
        if self.mirror is not None:
            try:
                self.mirror.save_build(rec)
            except Exception:  # noqa: BLE001 - the local file stays the source if the mirror is down
                pass

    # ---- public API ----

    def start(self, idea: dict | None = None, idea_file: str | None = None, improve: bool = False) -> dict:
        """Dispatch a build. Pass the full idea dict (from a live Generate run)
        or the name of an idea JSON that already lives in scripts/."""
        inputs: dict[str, str] = {"improve": "1" if improve else "0"}
        if idea is not None:
            inputs["idea_json"] = json.dumps(validate_idea(idea), ensure_ascii=False)
        elif idea_file is not None:
            if not _IDEA_FILE.match(idea_file):
                raise BuildError("bad idea file name")
            inputs["idea_file"] = idea_file
        else:
            raise BuildError("idea or idea_file is required")

        active = [b for b in self._load() if b["stage"] in ACTIVE]
        if active:
            raise BuildBusy(self._public(active[-1]))

        status, _ = self._api("POST", f"/actions/workflows/{self.workflow}/dispatches",
                              {"ref": "main", "inputs": inputs})
        if status == 404:
            raise BuildError("build workflow not found on GitHub")
        if status != 204:
            raise BuildError(f"GitHub refused the build dispatch (HTTP {status})")

        name = (idea or {}).get("name") or (idea_file or "idea").replace("idea_", "").replace(".json", "")
        slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")[:32] or "build"
        rec = {
            "id": f"{slug}-{int(self.now())}",
            "idea_name": str(name),
            "dispatched_at": self.now(),
            "run_id": None,
            "run_url": None,
            "stage": "queued",
            "detail": "waiting for GitHub to pick up the build",
            "artifact_id": None,
            "apk_name": None,
            "sha256": None,
        }
        self._put(rec)
        return self._public(rec)

    def list_public(self, limit: int = 50) -> list[dict]:
        """Every stored build, newest first, in the public shape. Read only: it
        does not poll GitHub, so a running build shows its last known stage;
        /builds/latest and /builds/{id} are the ones that refresh."""
        builds = self._load()[-int(limit):]
        return [self._public(r) | {"at": r.get("at") or r.get("created_at")} for r in reversed(builds)]

    def latest(self) -> dict:
        builds = self._load()
        if not builds:
            raise BuildNotFound("no builds yet")
        return self.status(builds[-1]["id"])

    def status(self, build_id: str) -> dict:
        rec = self._get(build_id)
        if rec["stage"] not in ACTIVE:
            return self._public(rec)

        if rec["run_id"] is None:
            rec = self._match_run(rec)

        if rec["run_id"] is not None:
            rec = self._refresh(rec)
        self._put(rec)
        return self._public(rec)

    def apk(self, build_id: str) -> tuple[bytes, str, str]:
        """Return (apk_bytes, filename, sha256) for a finished build."""
        rec = self._get(build_id)
        if rec["stage"] != "done" or rec["artifact_id"] is None:
            raise BuildError("build has no APK to download")
        status, data = self.fetcher(
            "GET", f"https://api.github.com/repos/{self.repo}/actions/artifacts/{rec['artifact_id']}/zip",
            {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {self.token}",
             "X-GitHub-Api-Version": "2022-11-28"}, None)
        if status != 200:
            raise BuildError(f"could not download the build artifact (HTTP {status})")
        try:
            zf = zipfile.ZipFile(io.BytesIO(data))
            apk_entry = next(n for n in zf.namelist() if n.endswith(".apk"))
            apk = zf.read(apk_entry)
        except (zipfile.BadZipFile, StopIteration) as e:
            raise BuildError("the build artifact did not contain an APK") from None
        sha = hashlib.sha256(apk).hexdigest()
        rec["sha256"] = sha
        rec["apk_name"] = apk_entry
        self._put(rec)
        return apk, apk_entry, sha

    # ---- internals ----

    def _match_run(self, rec: dict) -> dict:
        status, data = self._api("GET", f"/actions/workflows/{self.workflow}/runs"
                                         f"?event=workflow_dispatch&per_page=5")
        if status != 200 or not data:
            raise BuildError(f"could not list build runs (HTTP {status})")
        runs = data.get("workflow_runs", [])
        dispatched = rec["dispatched_at"]
        for r in runs:
            created = r.get("created_at", "")
            try:
                from datetime import datetime, timezone
                ts = datetime.strptime(created, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
            except ValueError:
                continue
            if ts >= dispatched - 120:
                rec["run_id"] = r["id"]
                rec["run_url"] = r.get("html_url")
                break
        if rec["run_id"] is None:
            waited = self.now() - dispatched
            if waited > 600:
                rec["stage"] = "failed"
                rec["detail"] = "the build never appeared on GitHub (dispatch was accepted but no run started)"
            else:
                rec["detail"] = "waiting for the GitHub run to appear"
        return rec

    def _refresh(self, rec: dict) -> dict:
        status, run = self._api("GET", f"/actions/runs/{rec['run_id']}")
        if status != 200 or not run:
            raise BuildError(f"could not read the build run (HTTP {status})")
        if run.get("status") == "completed":
            if run.get("conclusion") == "success":
                status2, arts = self._api("GET", f"/actions/runs/{rec['run_id']}/artifacts")
                artifact = None
                if status2 == 200 and arts:
                    artifact = next((a for a in arts.get("artifacts", [])
                                     if a.get("name") == "build-result" and not a.get("expired")), None)
                if artifact is None:
                    rec["stage"] = "failed"
                    rec["detail"] = "the build finished but no downloadable APK artifact was found"
                else:
                    rec["artifact_id"] = artifact["id"]
                    rec["stage"] = "done"
                    rec["detail"] = "APK is ready to download"
            else:
                rec["stage"] = "failed"
                rec["detail"] = self._failed_step(rec["run_id"]) or f"build {run.get('conclusion', 'failed')}"
        else:
            status2, jobs = self._api("GET", f"/actions/runs/{rec['run_id']}/jobs")
            names = [j.get("name", "") for j in (jobs or {}).get("jobs", []) if j.get("status") == "in_progress"] \
                if status2 == 200 and jobs else []
            if any("build" in n and "generate" not in n for n in names):
                rec["stage"] = "building"
                rec["detail"] = "compiling the APK"
            elif names:
                rec["stage"] = "generating"
                rec["detail"] = "generating the app with the AI managers"
            else:
                rec["stage"] = "queued"
                rec["detail"] = "waiting for a free build machine"
        return rec

    def _failed_step(self, run_id: int) -> str | None:
        status, jobs = self._api("GET", f"/actions/runs/{run_id}/jobs")
        if status != 200 or not jobs:
            return None
        for j in jobs.get("jobs", []):
            for st in j.get("steps", []):
                if st.get("conclusion") == "failure":
                    return self._plain_failure(st.get("name") or "unknown")
        return None

    _KNOWN_FAILURES = {
        "Fail when the generated app did not compile":
            "the generated app did not compile; the build report in the ZIP has the details",
        "Plan and generate the app":
            "the AI managers failed while planning or generating the app",
    }

    def _plain_failure(self, step_name: str) -> str:
        return self._KNOWN_FAILURES.get(step_name, f"failed at step: {step_name}")

    def _public(self, rec: dict) -> dict:
        return {k: rec[k] for k in ("id", "idea_name", "stage", "detail", "run_url", "sha256", "apk_name")} \
             | {"active": rec["stage"] in ACTIVE}
