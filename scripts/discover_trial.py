"""Real discovery run: Innovation manager proposes ideas, real public research,
8-manager evaluation, CEO decision. Writes discover_result.json. Never prints keys."""
from __future__ import annotations

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from octavera.discovery import IdeaStore  # noqa: E402
from octavera.pipeline import discover_and_evaluate  # noqa: E402
from octavera.providers import build_ceo_router_from_env, build_router_from_env  # noqa: E402
from octavera.research import ResearchRunner, default_connectors, http_fetcher  # noqa: E402

CATEGORY = os.environ.get("CATEGORY") or "personal_organization"
COUNT = int(os.environ.get("COUNT") or "2")


def main() -> int:
    env = dict(os.environ)
    env.setdefault("GEMINI_MODEL", "gemini-3.5-flash-lite")
    env.setdefault("GEMINI_CEO_MODEL", "gemini-3.1-pro-preview")
    router, ceo = build_router_from_env(env), build_ceo_router_from_env(env)
    if router is None:
        print("no providers configured")
        return 1
    store = IdeaStore(os.path.join(tempfile.mkdtemp(), "ideas.json"))
    runner = ResearchRunner(default_connectors(), http_fetcher(env))
    out = discover_and_evaluate(router, ceo, runner, store, CATEGORY, COUNT)
    out["usage"] = router.usage_log + ceo.usage_log
    with open("discover_result.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    for r in out["results"]:
        ev = r["evaluation"]
        print(r["idea"]["name"], "|", ev["status"], "|", ev["score"] and (ev["score"]["overall"], ev["score"]["band"], ev["score"]["evidence_confidence"]))
    print("duplicates dropped:", len(out["duplicates_dropped"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
