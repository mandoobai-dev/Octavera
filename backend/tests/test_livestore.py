import json
import os

from fastapi.testclient import TestClient

from octavera.api import app
from octavera.livestore import LiveStore


def rec(name, overall, status="approved", band="strong"):
    return {"idea": {"name": name, "description": "d"},
            "evaluation": {"status": status, "score": {"overall": overall, "band": band}}}


def test_save_list_orders_by_score_and_upserts(tmp_path):
    s = LiveStore(tmp_path / "t.db")
    assert s.save_results("x", [rec("A", 60), rec("B", 80), rec("C", 40, "rejected", "postpone")]) == 3
    assert [r["idea"]["name"] for r in s.list_ideas()] == ["B", "A", "C"]
    s.save_results("x", [rec("A", 90)])  # same idea again: updated, not duplicated
    names = [r["idea"]["name"] for r in s.list_ideas()]
    assert names == ["A", "B", "C"]
    assert [r["idea"]["name"] for r in s.list_ideas(status="rejected")] == ["C"]


def test_unshowable_records_are_skipped(tmp_path):
    s = LiveStore(tmp_path / "t.db")
    assert s.save_results("x", [{"idea": {"name": "NoScore"}, "evaluation": {}}, {"idea": {}, "evaluation": {"score": {"overall": 5}}}]) == 0


def test_persists_across_instances(tmp_path):
    LiveStore(tmp_path / "t.db").save_results("x", [rec("A", 70)])
    assert len(LiveStore(tmp_path / "t.db").list_ideas()) == 1


def test_stats_counts_ideas_and_builds(tmp_path):
    s = LiveStore(tmp_path / "t.db")
    s.save_results("x", [rec("A", 70), rec("B", 30, "rejected", "postpone")])
    st = s.stats([{"stage": "done"}, {"stage": "done"}, {"stage": "failed"}, {"stage": "building"}])
    assert st == {"total_ideas": 2, "approved": 1, "rejected": 1, "apps_generated": 2,
                  "builds_ok": 2, "builds_failed": 1, "active_tasks": 1}


def test_empty_stats_are_zero(tmp_path):
    assert LiveStore(tmp_path / "t.db").stats([])["total_ideas"] == 0


def test_api_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("OCTAVERA_DATA_DIR", str(tmp_path))
    c = TestClient(app)
    assert c.get("/api/v1/ideas").json() == {"results": [], "count": 0}
    LiveStore(os.path.join(tmp_path, "octavera.db")).save_results("x", [rec("A", 70)])
    r = c.get("/api/v1/ideas").json()
    assert r["count"] == 1 and r["results"][0]["idea"]["name"] == "A"
    assert c.get("/api/v1/stats").json()["total_ideas"] == 1




class _FakeResp:
    def __init__(self, payload): self.payload = payload
    def read(self): return json.dumps(self.payload).encode()
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_d1_backend_sends_sql_and_parses_results(monkeypatch):
    from octavera import livestore
    seen = {}

    def fake_urlopen(req, timeout=0):
        seen["url"] = req.full_url
        seen["auth"] = req.get_header("Authorization")
        seen["body"] = json.loads(req.data)
        return _FakeResp({"success": True, "result": [{"results": [{"n": 3}]}]})

    monkeypatch.setattr(livestore.urllib.request, "urlopen", fake_urlopen)
    rows = livestore.D1Backend("acc1", "db1", "tok").run("SELECT ? AS n", [3])
    assert rows == [{"n": 3}]
    assert seen["url"].endswith("/accounts/acc1/d1/database/db1/query")
    assert seen["auth"] == "Bearer tok"
    assert seen["body"] == {"sql": "SELECT ? AS n", "params": [3]}


def test_d1_failure_raises_without_leaking_token(monkeypatch):
    import pytest
    from octavera import livestore

    def boom(req, timeout=0):
        raise livestore.urllib.error.HTTPError(req.full_url, 403, "no", {}, None)

    monkeypatch.setattr(livestore.urllib.request, "urlopen", boom)
    with pytest.raises(RuntimeError) as e:
        livestore.D1Backend("a", "d", "SECRET").run("SELECT 1")
    assert "SECRET" not in str(e.value)


def test_backend_from_env_picks_d1_only_when_all_vars_set(monkeypatch, tmp_path):
    from octavera import livestore
    for k in ("CF_D1_ACCOUNT_ID", "CF_D1_DATABASE_ID", "CF_D1_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    assert isinstance(livestore.backend_from_env(tmp_path / "x.db"), livestore.SqliteBackend)
    monkeypatch.setenv("CF_D1_ACCOUNT_ID", "a"); monkeypatch.setenv("CF_D1_DATABASE_ID", "d")
    assert isinstance(livestore.backend_from_env(tmp_path / "x.db"), livestore.SqliteBackend)
    monkeypatch.setenv("CF_D1_TOKEN", "t")
    assert isinstance(livestore.backend_from_env(tmp_path / "x.db"), livestore.D1Backend)
