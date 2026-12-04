"""Milestone 5: build report and APK validation (plan sec. 9). The build itself
runs in an isolated CI job with no secrets. This module only inspects what the
build produced: it never reports success unless the APK file exists, is a
valid zip, and contains the parts an installable Android app must have."""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path


class ApkError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_apk(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise ApkError("apk file does not exist")
    size = p.stat().st_size
    if size < 100_000:
        raise ApkError(f"apk is too small to be real ({size} bytes)")
    try:
        z = zipfile.ZipFile(p)
        bad = z.testzip()
    except zipfile.BadZipFile:
        raise ApkError("apk is not a valid zip") from None
    if bad:
        raise ApkError(f"corrupt entry in apk: {bad}")
    names = z.namelist()
    if "AndroidManifest.xml" not in names:
        raise ApkError("AndroidManifest.xml missing")
    dex = [n for n in names if re.fullmatch(r"classes\d*\.dex", n)]
    if not dex:
        raise ApkError("no classes.dex")
    abis = sorted({n.split("/")[1] for n in names if n.startswith("lib/") and n.count("/") >= 2})
    return {"file": p.name, "size_bytes": size, "sha256": sha256_file(p), "entries": len(names),
            "dex_files": dex, "abis": abis, "has_flutter_assets": any(n.startswith("assets/flutter_assets/") for n in names)}


def parse_test_summary(text: str) -> dict:
    """Counts from `flutter test` output (expanded or compact reporter)."""
    clean = re.sub(r"\x1b\[[0-9;]*m", "", text)
    m = re.findall(r"\+(\d+)(?: ~(\d+))?(?: -(\d+))?: ", clean)
    if not m:
        # GitHub Actions reporter: "N tests passed." / "N tests passed, M failed."
        g = re.search(r"(\d+) tests? passed(?:, (\d+) failed)?", clean)
        if g:
            return {"passed": int(g.group(1)), "failed": int(g.group(2) or 0), "ran": True,
                    "all_passed": not g.group(2)}
        return {"passed": 0, "failed": 0, "ran": False}
    passed, _skipped, failed = m[-1]
    return {"passed": int(passed), "failed": int(failed or 0), "ran": True,
            "all_passed": "All tests passed" in clean}


def parse_analyze_summary(text: str) -> dict:
    clean = re.sub(r"\x1b\[[0-9;]*m", "", text)
    kinds = re.findall(r"^\s*(error|warning|info)\s+\u2022", clean, re.M)
    return {"errors": kinds.count("error"), "warnings": kinds.count("warning"), "infos": kinds.count("info")}


def parse_gradle_ids(gradle_text: str) -> dict:
    m = re.search(r'applicationId\s*=?\s*"([^"]+)"', gradle_text)
    return {"package_id": m.group(1) if m else None}


def build_report(*, name: str, version: str, package_id: str | None, apk: dict | None, analyze_text: str,
                 test_text: str, signing: str, build_ok: bool, now: datetime | None = None) -> dict:
    """`success` is true only with: an APK that passed validation, analyze with
    0 errors, and tests that ran with 0 failures."""
    an, ts = parse_analyze_summary(analyze_text), parse_test_summary(test_text)
    reasons = []
    if not build_ok:
        reasons.append("flutter build apk failed")
    if apk is None:
        reasons.append("no valid APK")
    if an["errors"]:
        reasons.append(f"analyze reported {an['errors']} errors")
    if not ts["ran"] or ts["failed"]:
        reasons.append("tests did not run cleanly")
    return {"app_name": name, "version": version, "package_id": package_id,
            "built_at_utc": (now or datetime.now(timezone.utc)).strftime("%Y-%m-%d %H:%M:%S"),
            "signing": signing, "analyze": an, "tests": ts, "apk": apk,
            "success": not reasons, "failure_reasons": reasons}


def report_markdown(r: dict) -> str:
    apk = r["apk"] or {}
    lines = [f"# Build report: {r['app_name']} {r['version']}", "",
             f"- Result: {'SUCCESS' if r['success'] else 'FAILED'}",
             f"- Package id: {r['package_id']}", f"- Built (UTC): {r['built_at_utc']}",
             f"- Signing: {r['signing']}",
             f"- Analyze: {r['analyze']['errors']} errors, {r['analyze']['warnings']} warnings, {r['analyze']['infos']} infos",
             f"- Tests: {r['tests']['passed']} passed, {r['tests']['failed']} failed"]
    if apk:
        lines += [f"- APK: {apk['file']} ({apk['size_bytes']} bytes)", f"- SHA-256: {apk['sha256']}",
                  f"- Architectures: {', '.join(apk['abis']) or 'none found'}"]
    if r["failure_reasons"]:
        lines += ["", "Failure reasons: " + "; ".join(r["failure_reasons"])]
    return "\n".join(lines) + "\n"


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
