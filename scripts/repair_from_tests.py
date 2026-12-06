"""One repair round driven by the generated app's own test failures (Batch 2).

Runs in the generate job WITH provider keys, so it never executes generated
code: it only reads test_gen.txt (written by an earlier step that had no keys),
asks the model to rewrite the screen files named in the failure stacks, and
re-validates them with the same validator. Safe to fail: the workflow ignores
a non-zero exit and the build job still runs its own tests and reports them.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from octavera.generator import repair_files  # noqa: E402
from octavera.providers import build_router_from_env  # noqa: E402
from octavera.repair import parse_test_failures  # noqa: E402


def main() -> int:
    text = open("test_gen.txt", encoding="utf-8", errors="replace").read() if os.path.isfile("test_gen.txt") else ""
    fails = parse_test_failures(text)
    plan = json.load(open("plan.json", encoding="utf-8"))
    note = {"failing_screens": sorted(fails), "repaired": []}
    if not fails:
        print("no screen-level test failures to repair")
    else:
        env = dict(os.environ)
        env.setdefault("GEMINI_MODEL", "gemini-3.5-flash-lite")
        router = build_router_from_env(env)
        if router is None:
            print("no providers configured")
            note["skipped"] = "no providers"
        else:
            from octavera.generator import snake
            root = os.path.join("generated_project", snake(plan["name"]))
            files = {}
            for sub in ("lib", "test"):
                for dp, _, fns in os.walk(os.path.join(root, sub)):
                    for fn in fns:
                        full = os.path.join(dp, fn)
                        files[os.path.relpath(full, root)] = open(full, encoding="utf-8").read()
            changed = repair_files(router, plan, files, "", fails)
            for rel in changed:
                with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
                    f.write(files[rel])
            note["repaired"] = changed
            note["usage_calls"] = len(router.usage_log)
            print("test-driven repair changed:", changed)
    plan["test_repair"] = note
    with open("plan.json", "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
