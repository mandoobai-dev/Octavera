"""Durable store for discovered and evaluated ideas (SQLite, standard library).

Backends: SQLite file, or Cloudflare D1 when CF_D1_* env vars are set. Why: the API had no persistence at all, so every restart lost the
ideas the managers had scored. One file, no server, atomic writes. Point
OCTAVERA_DATA_DIR at a persistent disk (a free Render service has none: its
disk is wiped on every deploy, see docs/CONNECT_AR.md for the options).
Postgres (db/migrations) remains the target for multi-user mode.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS ideas (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT '',
  score INTEGER NOT NULL DEFAULT 0,
  band TEXT NOT NULL DEFAULT '',
  payload TEXT NOT NULL,
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ideas_score ON ideas (score DESC, updated_at DESC);
CREATE TABLE IF NOT EXISTS builds (
  id TEXT PRIMARY KEY,
  stage TEXT NOT NULL,
  payload TEXT NOT NULL,
  updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS manager_runs (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  status TEXT NOT NULL,
  payload TEXT NOT NULL,
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS manager_runs_time ON manager_runs (created_at DESC);
CREATE TABLE IF NOT EXISTS rejected_ideas (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  reason TEXT NOT NULL,
  payload TEXT NOT NULL,
  created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS provider_usage (
  day TEXT NOT NULL,
  provider TEXT NOT NULL,
  requests INTEGER NOT NULL DEFAULT 0,
  tokens INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, provider)
);
"""


def _idea_id(rec: dict) -> str:
    idea = rec.get("idea") or {}
    raw = idea.get("id") or idea.get("name") or json.dumps(idea, sort_keys=True)
    return hashlib.sha1(str(raw).encode("utf-8")).hexdigest()[:16]


_STATEMENTS = [x.strip() for x in _SCHEMA_SQL.split(";") if x.strip()]


class SqliteBackend:
    """Local file. Fine for tests and for a host with a persistent disk."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def run(self, sql: str, params: list | tuple = ()) -> list[dict]:
        c = sqlite3.connect(self.path, timeout=10)
        try:
            c.execute("PRAGMA journal_mode=WAL")
            c.row_factory = sqlite3.Row
            rows = [dict(r) for r in c.execute(sql, list(params)).fetchall()]
            c.commit()
            return rows
        finally:
            c.close()


class D1Backend:
    """Cloudflare D1 over its REST API (standard library only).

    Why: a free Render service has no durable disk and its free Postgres
    expires after 30 days. D1 is free, permanent and needs no card.
    """

    def __init__(self, account_id: str, database_id: str, token: str, timeout: float = 15):
        self.url = (f"https://api.cloudflare.com/client/v4/accounts/{account_id}"
                    f"/d1/database/{database_id}/query")
        self.token = token
        self.timeout = timeout

    def run(self, sql: str, params: list | tuple = ()) -> list[dict]:
        body = json.dumps({"sql": sql, "params": list(params)}).encode("utf-8")
        req = urllib.request.Request(self.url, data=body, method="POST", headers={
            "Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"D1 HTTP {e.code}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            raise RuntimeError(f"D1 unreachable: {type(e).__name__}") from None
        if not data.get("success"):
            raise RuntimeError("D1 query failed")
        res = data.get("result") or [{}]
        return list(res[0].get("results") or [])


def backend_from_env(default_path: str | Path):
    """D1 when all three CF_D1_* variables are set, otherwise a local SQLite file."""
    acc, db, tok = (os.environ.get(k, "") for k in ("CF_D1_ACCOUNT_ID", "CF_D1_DATABASE_ID", "CF_D1_TOKEN"))
    if acc and db and tok:
        return D1Backend(acc, db, tok)
    return SqliteBackend(default_path)


class LiveStore:
    def __init__(self, path_or_backend, now=time.time):
        self.db = (path_or_backend if hasattr(path_or_backend, "run")
                   else SqliteBackend(path_or_backend))
        self.now = now
        for st in _STATEMENTS:
            self.db.run(st)

    def save_results(self, category: str, results: list[dict]) -> int:
        """Upsert discovery results ({idea, evaluation, ...}). Returns rows written."""
        n = 0
        t = self.now()
        for rec in results:
            idea = rec.get("idea") or {}
            ev = rec.get("evaluation") or {}
            score = (ev.get("score") or {})
            if not idea.get("name") or not score:
                continue  # never store a record we could not show
            iid = _idea_id(rec)
            self.db.run(
                """INSERT INTO ideas (id, name, category, status, score, band, payload, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET status=excluded.status, score=excluded.score,
                     band=excluded.band, payload=excluded.payload, updated_at=excluded.updated_at""",
                (iid, str(idea["name"])[:200], category[:80], str(ev.get("status", ""))[:20],
                 int(score.get("overall", 0)), str(score.get("band", ""))[:20],
                 json.dumps(rec, ensure_ascii=False), t, t))
            n += 1
        return n

    def list_ideas(self, limit: int = 50, status: str | None = None) -> list[dict]:
        limit = max(1, min(int(limit), 200))
        q = "SELECT payload FROM ideas"
        args: list = []
        if status:
            q += " WHERE status = ?"
            args.append(status)
        q += " ORDER BY score DESC, updated_at DESC LIMIT ?"
        args.append(limit)
        return [json.loads(r["payload"]) for r in self.db.run(q, args)]

    def save_run(self, rec: dict) -> None:
        """Store one manager-run record (see runs.build_run)."""
        self.db.run("INSERT OR REPLACE INTO manager_runs (id, kind, status, payload, created_at) VALUES (?,?,?,?,?)",
                    (str(rec["id"]), str(rec["kind"])[:40], str(rec["status"])[:20],
                     json.dumps(rec, ensure_ascii=False), float(rec.get("at") or self.now())))

    def save_build(self, rec: dict) -> None:
        """Durable copy of one build record (survives a host redeploy)."""
        self.db.run("INSERT OR REPLACE INTO builds (id, stage, payload, updated_at) VALUES (?,?,?,?)",
                    (str(rec["id"]), str(rec.get("stage", ""))[:30], json.dumps(rec, ensure_ascii=False), float(self.now())))

    def list_builds(self, limit: int = 50) -> list[dict]:
        rows = self.db.run("SELECT payload FROM builds ORDER BY updated_at DESC LIMIT ?", [int(limit)])
        return [json.loads(r["payload"]) for r in rows]

    def save_rejected(self, dropped: list[dict]) -> int:
        """Keep ideas that were dropped (duplicates) with the reason and what they matched."""
        n = 0
        for d in dropped:
            name = str((d.get("idea") or {}).get("name") or d.get("name") or "").strip()
            if not name:
                continue
            rid = hashlib.sha1(f"{name}|{d.get('similar_to','')}".encode("utf-8")).hexdigest()[:16]
            reason = f"{d.get('reason', 'duplicate')}: matched '{d.get('similar_to', '')}' at {d.get('similarity', '')}"
            self.db.run("INSERT OR REPLACE INTO rejected_ideas (id, name, reason, payload, created_at) VALUES (?,?,?,?,?)",
                        (rid, name[:200], reason[:300], json.dumps(d, ensure_ascii=False), self.now()))
            n += 1
        return n

    def list_rejected(self, limit: int = 50) -> list[dict]:
        rows = self.db.run("SELECT name, reason, payload, created_at FROM rejected_ideas ORDER BY created_at DESC LIMIT ?",
                           [max(1, min(int(limit), 100))])
        return [{"name": r["name"], "reason": r["reason"], "at": r["created_at"],
                 "idea": (json.loads(r["payload"]).get("idea") or {})} for r in rows]

    def known_names_and_ideas(self) -> list[dict]:
        """Ideas saved in the durable store, as dedupe context (the JSON file is lost on a redeploy)."""
        out = []
        for r in self.db.run("SELECT payload FROM ideas ORDER BY updated_at DESC LIMIT 200"):
            idea = (json.loads(r["payload"]).get("idea") or {})
            if idea.get("name") and idea.get("description"):
                idea.setdefault("problem", "")
                out.append(idea)
        return out

    def add_usage(self, day: str, provider: str, tokens: int = 0) -> None:
        self.db.run("INSERT OR IGNORE INTO provider_usage (day, provider, requests, tokens) VALUES (?,?,0,0)", (day, provider))
        self.db.run("UPDATE provider_usage SET requests = requests + 1, tokens = tokens + ? WHERE day = ? AND provider = ?",
                    (int(tokens), day, provider))

    def get_usage(self, day: str, provider: str) -> tuple[int, int]:
        rows = self.db.run("SELECT requests, tokens FROM provider_usage WHERE day = ? AND provider = ?", (day, provider))
        return (int(rows[0]["requests"]), int(rows[0]["tokens"])) if rows else (0, 0)

    def list_runs(self, limit: int = 10) -> list[dict]:
        limit = max(1, min(int(limit), 50))
        rows = self.db.run("SELECT payload FROM manager_runs ORDER BY created_at DESC LIMIT ?", [limit])
        return [json.loads(r["payload"]) for r in rows]

    def stats(self, builds: list[dict]) -> dict:
        row = self.db.run(
            """SELECT COUNT(*) AS total,
                      COALESCE(SUM(status='approved'),0) AS approved,
                      COALESCE(SUM(status='rejected'),0) AS rejected
               FROM ideas""")[0]
        stages = [b.get("stage") for b in builds]
        return {
            "total_ideas": int(row["total"]),
            "approved": int(row["approved"]),
            "rejected": int(row["rejected"]),
            "apps_generated": stages.count("done"),
            "builds_ok": stages.count("done"),
            "builds_failed": stages.count("failed"),
            "active_tasks": sum(1 for s in stages if s in ("queued", "generating", "building")),
        }
