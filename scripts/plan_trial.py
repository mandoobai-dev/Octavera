"""Real M4 run: plan (PRD, stories, screens, architecture) and generate the
Flutter project for the saved MicroHabit Loop idea (output of discovery run #1)
through real providers. Writes plan.json and generated_project/. The workflow
then runs flutter analyze and flutter test on the result. Never prints keys."""
from __future__ import annotations

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from octavera.flaws import find_flaws, flaw_report  # noqa: E402
from octavera.improve import apply as apply_improvements, bump_pubspec, propose  # noqa: E402
from octavera.generator import generate_project, parse_analyzer_errors, repair_files, snake  # noqa: E402
from octavera.planning import plan_project  # noqa: E402
from octavera.providers import build_ceo_router_from_env, build_router_from_env  # noqa: E402


def improve_version(router, plan, files, root, write) -> None:
    """Version 0.1.1: keep the 0.1.0 files as baseline, apply up to 3 AI-proposed
    improvements, re-run analyze, keep the result only if it has no errors."""
    import shutil
    pkg = snake(plan["name"])
    base_root = os.path.join("baseline_project", pkg)
    shutil.rmtree("baseline_project", ignore_errors=True)
    shutil.copytree(root, base_root, ignore=shutil.ignore_patterns("build", ".dart_tool"))
    baseline = dict(files)
    out = subprocess.run(["flutter", "analyze"], cwd=root, capture_output=True, text=True).stdout
    notes = "\n".join(l.strip()[:160] for l in out.splitlines() if " • " in l and l.strip().startswith("error"))[:800]
    notes += "\n" + flaw_report(find_flaws(plan, files))
    items = propose(router, plan, files, notes)
    new, log = apply_improvements(router, plan, files, pkg, items)
    result = {"proposed": items, "log": log, "kept": False}
    if any(e["applied"] for e in log):
        new["pubspec.yaml"], version = bump_pubspec(new["pubspec.yaml"])
        files.clear()
        files.update(new)
        write()
        errs = parse_analyzer_errors(subprocess.run(["flutter", "analyze"], cwd=root, capture_output=True, text=True).stdout)
        print("improve: analyze errors after improvement:", sum(len(v) for v in errs.values()))
        if errs:
            files.clear()
            files.update(baseline)
            write()
            result["reverted"] = "analyzer errors after improvement"
        else:
            result.update(kept=True, version=version)
    print("improve:", json.dumps(result)[:800])
    plan["improvement"] = result


def main() -> int:
    env = dict(os.environ)
    env.setdefault("GEMINI_MODEL", "gemini-3.5-flash-lite")
    env.setdefault("GEMINI_CEO_MODEL", "gemini-3.1-pro-preview")
    router = build_router_from_env(env)
    if router is None:
        print("no providers configured")
        return 1
    idea_name = os.path.basename(env.get("IDEA_FILE") or "idea_microhabit.json")  # file name only, inside scripts/
    idea = json.load(open(os.path.join(os.path.dirname(__file__), idea_name), encoding="utf-8"))
    plan = plan_project(router, idea)
    files = generate_project(router, plan)
    root = os.path.join("generated_project", snake(plan["name"]))

    def write():
        for rel, text in files.items():
            path = os.path.join(root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)

    write()
    subprocess.run(["flutter", "pub", "get"], cwd=root, capture_output=True, text=True)
    rounds = []
    for n in range(3):  # analysis, then up to 2 repair rounds
        out = subprocess.run(["flutter", "analyze"], cwd=root, capture_output=True, text=True).stdout
        errs = parse_analyzer_errors(out)
        flaws = find_flaws(plan, files)
        rounds.append({"round": n, "error_files": {k: len(v) for k, v in errs.items()},
                       "flaws": {k: v for k, v in flaws.items()}})
        print("analyze round", n, "errors:", sum(len(v) for v in errs.values()), "flaws:", sum(len(v) for v in flaws.values()))
        if flaws:
            print(flaw_report(flaws))
        if (not errs and not flaws) or n == 2:
            break
        if not repair_files(router, plan, files, out, flaws):
            break
        write()
    plan["repair_rounds"] = rounds
    if env.get("IMPROVE") == "1" and not parse_analyzer_errors(subprocess.run(["flutter", "analyze"], cwd=root, capture_output=True, text=True).stdout):
        improve_version(router, plan, files, root, write)
    plan["usage"] = router.usage_log
    with open("plan.json", "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    print("project:", root, "files:", len(files), "screens:", len(plan["screens"]), "stories:", len(plan["user_stories"]))
    print("providers:", sorted({u["provider"] for u in plan["usage"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
