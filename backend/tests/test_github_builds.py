"""M8: GitHub build dispatch/status/download, all with a scripted fake fetcher.
No real network calls."""
import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from octavera.api import app
from octavera.github_builds import GitHubBuilds, BuildError, BuildBusy, BuildNotConfigured, validate_idea

IDEA = {
    "name": "MicroHabit Loop",
    "description": "tiny habits",
    "problem": "p",
    "audience": "a",
    "features": ["f1", "f2"],
    "search_terms": "habit tracker",
}

RUN = {"id": 777, "html_url": "https://github.com/x/runs/777",
       "created_at": "2026-12-05T10:00:30Z", "status": "completed", "conclusion": "success"}


def fake_fetcher(script):
    """script: list of (method, path-substring, status, payload)."""
    calls = []

    ordered = sorted(script, key=lambda row: -len(row[1]))  # longest path wins

    def fetch(method, url, headers, body):
        calls.append((method, url, body))
        for m, frag, status, payload in ordered:
            if m == method and frag in url:
                data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
                return status, data
        return 404, b'{"message":"not found"}'

    fetch.calls = calls
    return fetch


def builds(tmp_path, script, token="tok", now=1000.0):
    return GitHubBuilds(token=token, store=tmp_path / "builds.json",
                        fetcher=fake_fetcher(script), now=lambda: now)


def test_validate_idea():
    assert validate_idea(dict(IDEA))["name"] == "MicroHabit Loop"
    with pytest.raises(BuildError):
        validate_idea({"name": "x"})
    with pytest.raises(BuildError):
        validate_idea(dict(IDEA, features="not-a-list"))
    with pytest.raises(BuildError):
        validate_idea("nope")


def test_start_requires_token(tmp_path):
    with pytest.raises(BuildNotConfigured):
        builds(tmp_path, [], token="").start(idea=IDEA)


def test_start_dispatches_and_records(tmp_path):
    b = builds(tmp_path, [("POST", "/dispatches", 204, None)])
    r = b.start(idea=IDEA)
    assert r["stage"] == "queued" and r["active"] and r["idea_name"] == "MicroHabit Loop"
    method, url, body = b.fetcher.calls[0]
    payload = json.loads(body)
    assert payload["ref"] == "main"
    assert json.loads(payload["inputs"]["idea_json"])["name"] == "MicroHabit Loop"
    assert payload["inputs"]["improve"] == "0"


def test_start_rejects_second_active_build(tmp_path):
    b = builds(tmp_path, [("POST", "/dispatches", 204, None)])
    b.start(idea=IDEA)
    with pytest.raises(BuildBusy) as e:
        b.start(idea=IDEA)
    assert e.value.active["stage"] == "queued"


def test_start_validates_idea_file_name(tmp_path):
    b = builds(tmp_path, [("POST", "/dispatches", 204, None)])
    with pytest.raises(BuildError):
        b.start(idea_file="../etc/passwd")
    r = b.start(idea_file="idea_microhabit.json")
    assert r["stage"] == "queued"
    payload = json.loads(b.fetcher.calls[0][2])
    assert payload["inputs"]["idea_file"] == "idea_microhabit.json"
    assert "idea_json" not in payload["inputs"]


def test_status_full_flow_to_done_and_apk(tmp_path):
    apk_bytes = b"PK fake apk bytes"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("com.example.app-0.1.0-release.apk", apk_bytes)
    artifact_zip = buf.getvalue()
    script = [
        ("POST", "/dispatches", 204, None),
        ("GET", "/runs?event=workflow_dispatch", 200, {"workflow_runs": [RUN]}),
        ("GET", f"/runs/{RUN['id']}/artifacts", 200, {"artifacts": [{"id": 55, "name": "build-result", "expired": False}]}),
        ("GET", f"/runs/{RUN['id']}", 200, RUN),
        ("GET", "/artifacts/55/zip", 200, artifact_zip),
    ]
    b = builds(tmp_path, script)
    r = b.start(idea=IDEA)
    st = b.status(r["id"])
    assert st["stage"] == "done" and not st["active"] and st["run_url"].endswith("/777")
    data, name, sha = b.apk(r["id"])
    assert data == apk_bytes and name.endswith(".apk")
    import hashlib
    assert sha == hashlib.sha256(apk_bytes).hexdigest()
    assert b.status(r["id"])["sha256"] == sha


def test_status_stages(tmp_path):
    gen_running = {"jobs": [{"name": "generate", "status": "in_progress", "steps": []}]}
    build_running = {"jobs": [{"name": "build", "status": "in_progress", "steps": []}]}
    script = [
        ("POST", "/dispatches", 204, None),
        ("GET", "/runs?event=workflow_dispatch", 200, {"workflow_runs": [dict(RUN, status="in_progress", conclusion=None)]}),
        ("GET", f"/runs/{RUN['id']}", 200, dict(RUN, status="in_progress", conclusion=None)),
        ("GET", f"/runs/{RUN['id']}/jobs", 200, gen_running),
    ]
    b = builds(tmp_path, script)
    r = b.start(idea=IDEA)
    assert b.status(r["id"])["stage"] == "generating"

    script[3] = ("GET", f"/runs/{RUN['id']}/jobs", 200, build_running)
    b2 = builds(tmp_path, script)  # same store file
    assert b2.status(r["id"])["stage"] == "building"


def test_status_failed_names_the_step(tmp_path):
    failed = dict(RUN, conclusion="failure")
    jobs = {"jobs": [{"name": "build", "status": "completed", "steps": [
        {"name": "flutter test", "conclusion": "success"},
        {"name": "flutter build apk --release", "conclusion": "failure"},
    ]}]}
    script = [
        ("POST", "/dispatches", 204, None),
        ("GET", "/runs?event=workflow_dispatch", 200, {"workflow_runs": [failed]}),
        ("GET", f"/runs/{RUN['id']}", 200, failed),
        ("GET", f"/runs/{RUN['id']}/jobs", 200, jobs),
    ]
    b = builds(tmp_path, script)
    r = b.start(idea=IDEA)
    st = b.status(r["id"])
    assert st["stage"] == "failed" and "flutter build apk" in st["detail"]
    with pytest.raises(BuildError):
        b.apk(r["id"])


def test_status_run_never_appears(tmp_path):
    script = [
        ("POST", "/dispatches", 204, None),
        ("GET", "/runs?event=workflow_dispatch", 200, {"workflow_runs": []}),
    ]
    b = builds(tmp_path, script, now=1000.0)
    r = b.start(idea=IDEA)
    assert b.status(r["id"])["stage"] == "queued"  # still within the window
    b.now = lambda: 1000.0 + 700  # past the 600s window
    st = b.status(r["id"])
    assert st["stage"] == "failed" and "never appeared" in st["detail"]


def test_artifact_zip_without_apk_is_an_error(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("report.md", "no apk here")
    script = [
        ("POST", "/dispatches", 204, None),
        ("GET", "/runs?event=workflow_dispatch", 200, {"workflow_runs": [RUN]}),
        ("GET", f"/runs/{RUN['id']}", 200, RUN),
        ("GET", f"/runs/{RUN['id']}/artifacts", 200, {"artifacts": [{"id": 55, "name": "build-result", "expired": False}]}),
        ("GET", "/artifacts/55/zip", 200, buf.getvalue()),
    ]
    b = builds(tmp_path, script)
    r = b.start(idea=IDEA)
    b.status(r["id"])
    with pytest.raises(BuildError):
        b.apk(r["id"])


# ---- through the HTTP API ----

def api_client(monkeypatch, tmp_path, script, token="tok"):
    monkeypatch.setenv("OCTAVERA_SERVER_KEYS", "1")  # builds are owner-only (BYOK mode has them off)
    b = builds(tmp_path, script, token=token)
    import octavera.api as api
    monkeypatch.setattr(api, "_builds", lambda: b)
    return TestClient(app)


def test_api_503_without_token(monkeypatch, tmp_path):
    c = api_client(monkeypatch, tmp_path, [], token="")
    r = c.post("/api/v1/builds", json={"idea": IDEA})
    assert r.status_code == 503 and "not configured" in r.json()["detail"]


def test_api_start_status_download(monkeypatch, tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("app-release.apk", b"PK demo")
    script = [
        ("POST", "/dispatches", 204, None),
        ("GET", "/runs?event=workflow_dispatch", 200, {"workflow_runs": [RUN]}),
        ("GET", f"/runs/{RUN['id']}", 200, RUN),
        ("GET", f"/runs/{RUN['id']}/artifacts", 200, {"artifacts": [{"id": 55, "name": "build-result", "expired": False}]}),
        ("GET", "/artifacts/55/zip", 200, buf.getvalue()),
    ]
    c = api_client(monkeypatch, tmp_path, script)
    r = c.post("/api/v1/builds", json={"idea": IDEA})
    assert r.status_code == 200 and r.json()["stage"] == "queued"
    bid = r.json()["id"]

    assert c.post("/api/v1/builds", json={"idea": IDEA}).status_code == 409  # busy

    r = c.get(f"/api/v1/builds/{bid}")
    assert r.json()["stage"] == "done"

    r = c.get("/api/v1/builds/latest")
    assert r.json()["id"] == bid and r.json()["stage"] == "done"

    r = c.get("/api/v1/builds")  # the app's Apps/Progress screens read this list
    assert r.status_code == 200 and r.json()["count"] == 1
    assert r.json()["builds"][0]["id"] == bid and r.json()["builds"][0]["stage"] == "done"

    r = c.get(f"/api/v1/builds/{bid}/apk")
    assert r.status_code == 200 and r.content == b"PK demo"
    assert r.headers["X-Octavera-SHA256"]
    assert "app-release.apk" in r.headers["Content-Disposition"]


def test_api_unknown_build_404(monkeypatch, tmp_path):
    c = api_client(monkeypatch, tmp_path, [])
    assert c.get("/api/v1/builds/nope").status_code == 404
    assert c.get("/api/v1/builds/latest").status_code == 404
    assert c.get("/api/v1/builds").json() == {"builds": [], "count": 0}


def test_default_fetcher_strips_token_on_redirect():
    """The CDN must never see the GitHub token (the 401 download bug)."""
    import io as _io
    import urllib.error
    from octavera.github_builds import _default_fetcher

    seen = []

    class FakeOpener:
        def open(self, req, timeout=0):
            seen.append(dict(req.headers))
            if len(seen) == 1:
                raise urllib.error.HTTPError(
                    req.full_url, 302, "Found",
                    {"Location": "https://cdn.example/signed"}, None)
            return self

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        @property
        def status(self):
            return 200

        def read(self):
            return b"apk-bytes"

    status, data = _default_fetcher(
        "GET", "https://api.github.com/repos/x/y/actions/artifacts/1/zip",
        {"Authorization": "Bearer tok"}, None, opener=FakeOpener())
    assert status == 200 and data == b"apk-bytes"
    assert seen[0].get("Authorization") == "Bearer tok"
    assert "Authorization" not in seen[1]


def test_failed_step_gives_plain_reason(tmp_path):
    b = builds(tmp_path, [
        ("GET", "/actions/runs/777", 200, dict(RUN, conclusion="failure")),
        ("GET", "/actions/runs/777/jobs", 200, {"jobs": [{"steps": [
            {"name": "Fail when the generated app did not compile", "conclusion": "failure"}]}]}),
    ])
    b.store.parent.mkdir(parents=True, exist_ok=True)
    b._save([{"id": "b1", "idea_name": "X", "dispatched_at": 0.0, "run_id": 777,
              "run_url": None, "stage": "building", "detail": "", "artifact_id": None,
              "apk_name": None, "sha256": None}])
    st = b.status("b1")
    assert st["stage"] == "failed"
    assert st["detail"] == ("the generated app did not compile; the build report "
                            "in the ZIP has the details")
    assert "failed at step" not in st["detail"]
