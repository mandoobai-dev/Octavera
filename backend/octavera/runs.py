"""Batch 1: an honest record of every manager run.

Built only from what really happened: each evaluation's manager status and the
router usage log (provider, model, tokens, time). A manager counts as "ok" only
when its evaluation finished AND a provider call is on record for it. Nothing
here invents a result; a manager that did not run is "not_run", never "ok"."""
from __future__ import annotations

import time
import uuid
from collections import Counter

from .managers import MANAGERS


def summarize_usage(usage: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for u in usage:
        m = out.setdefault(u.get("manager", "?"), {"fallbacks": 0, "calls": 0, "tokens": 0, "ms": 0, "providers": Counter(), "models": set()})
        m["calls"] += 1
        m["fallbacks"] += 1 if u.get("fell_back_from") else 0
        m["tokens"] += int(u.get("tokens", 0))
        m["ms"] += int(u.get("ms", 0))
        m["providers"][u.get("provider", "?")] += 1
        if u.get("model"):
            m["models"].add(str(u["model"]))
    return out


def build_run(kind: str, subject: str, evaluations: list[dict], usage: list[dict], error: str | None = None,
              now=time.time) -> dict:
    """evaluations: state_to_dict results (manager_status, manager_errors). usage: router usage logs."""
    by_mgr = summarize_usage(usage)
    managers: dict[str, dict] = {}
    for role in MANAGERS:
        k = role.key
        u = by_mgr.get(k)
        statuses = [(e.get("manager_status") or {}).get(k, "idle") for e in evaluations]
        errs = [(e.get("manager_errors") or {}).get(k) for e in evaluations if (e.get("manager_errors") or {}).get(k)]
        if errs or "failed" in statuses:
            status = "failed"
        elif statuses and all(s == "done" for s in statuses) and u:
            status = "ok"
        else:
            status = "not_run"
        managers[k] = {
            "status": status,
            "calls": u["calls"] if u else 0,
            "tokens": u["tokens"] if u else 0,
            "fallbacks": u["fallbacks"] if u else 0,
            "avg_ms": int(u["ms"] / u["calls"]) if u and u["calls"] else 0,
            "providers": dict(u["providers"]) if u else {},
            "models": sorted(u["models"]) if u else [],
            "error": (errs[-1] if errs else None),
        }
    ok = sum(1 for m in managers.values() if m["status"] == "ok")
    status = "complete" if ok == len(MANAGERS) else ("partial" if ok else "failed")
    return {"id": uuid.uuid4().hex[:12], "at": int(now()), "kind": kind, "subject": subject[:200],
            "status": status, "managers_ok": ok, "managers_total": len(MANAGERS),
            "evaluations": len(evaluations), "managers": managers, "error": error}
