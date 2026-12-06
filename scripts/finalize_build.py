"""Inspect what the isolated build produced and write the build report.
Usage: finalize_build.py PROJECT_DIR PLAN_JSON ANALYZE_TXT TEST_TXT BUILD_OK(0|1) SIGNING_TEXT
Writes out/build_report.json, out/BUILD_REPORT.md and copies the APK to out/
only if it passed validation. Exit code 1 when the build is not a success."""
from __future__ import annotations

import json
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from octavera.builder import ApkError, build_report, parse_gradle_ids, report_markdown, validate_apk  # noqa: E402


def read(p):
    try:
        return open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def main() -> int:
    project, plan_path, analyze, tests, ok, signing = sys.argv[1:7]
    plan = json.load(open(plan_path, encoding="utf-8"))
    os.makedirs("out", exist_ok=True)
    apk_path = os.path.join(project, "build", "app", "outputs", "flutter-apk", "app-release.apk")
    apk, err = None, None
    try:
        apk = validate_apk(apk_path)
    except ApkError as e:
        err = str(e)
    gradle = read(os.path.join(project, "android", "app", "build.gradle.kts")) or read(os.path.join(project, "android", "app", "build.gradle"))
    pubspec = read(os.path.join(project, "pubspec.yaml"))
    version = next((l.split(":", 1)[1].strip() for l in pubspec.splitlines() if l.startswith("version:")), "0.0.0")
    rep = build_report(name=plan["name"], version=version, package_id=parse_gradle_ids(gradle)["package_id"], apk=apk,
                       analyze_text=read(analyze), test_text=read(tests), signing=signing, build_ok=ok == "1")
    if err:
        rep["apk_error"] = err
    json.dump(rep, open("out/build_report.json", "w"), indent=2)
    open("out/BUILD_REPORT.md", "w").write(report_markdown(rep))
    if rep["success"]:
        shutil.copy(apk_path, os.path.join("out", f"{rep['package_id']}-{version.split('+')[0]}-release.apk"))
    print(report_markdown(rep))
    return 0 if rep["success"] else 1


if __name__ == "__main__":
    sys.exit(main())
