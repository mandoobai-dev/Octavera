"""Drift check (Batch 6). Re-scores saved ideas with the live managers and compares
with the saved overall score. Input: a JSON file [{"name", "idea_text", "old"}, ...]
with GENERIC idea text only. Needs provider keys in the environment; spends
about 9 provider calls per idea. Prints the report; changes nothing.
Usage: python scripts/drift_check.py ideas.json"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from octavera.collaboration import run_evaluation, state_to_dict  # noqa: E402
from octavera.providers import build_ceo_router_from_env, build_router_from_env  # noqa: E402
from octavera.rubric import drift_report  # noqa: E402


def main(path: str) -> int:
    items = json.load(open(path, encoding="utf-8"))
    router = build_router_from_env(dict(os.environ))
    if router is None:
        print("no provider keys configured")
        return 2
    ceo = build_ceo_router_from_env(dict(os.environ))
    pairs = []
    for it in items:
        d = state_to_dict(run_evaluation(router, it["idea_text"], ceo))
        if d.get("score"):
            pairs.append({"name": it["name"], "old": it["old"], "new": d["score"]["overall"]})
        else:
            print(f"{it['name']}: no score ({d['status']})")
    print(json.dumps(drift_report(pairs), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
