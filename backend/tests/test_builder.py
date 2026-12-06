"""M5 build report and APK validation. The APKs here are synthetic zip files used
only to test the validator's rejections; a real APK comes from the CI build."""
import zipfile
from datetime import datetime, timezone

import pytest

from octavera.builder import (ApkError, build_report, parse_analyze_summary, parse_gradle_ids, parse_test_summary,
                              report_markdown, validate_apk)


def make_apk(tmp_path, names, pad=200_000):
    p = tmp_path / "a.apk"
    with zipfile.ZipFile(p, "w", zipfile.ZIP_STORED) as z:
        for n in names:
            z.writestr(n, "x")
        z.writestr("pad.bin", b"0" * pad)
    return p


def test_validate_accepts_minimal_structure(tmp_path):
    p = make_apk(tmp_path, ["AndroidManifest.xml", "classes.dex", "lib/arm64-v8a/libapp.so", "assets/flutter_assets/x"])
    info = validate_apk(p)
    assert info["abis"] == ["arm64-v8a"] and info["has_flutter_assets"] and len(info["sha256"]) == 64


@pytest.mark.parametrize("names", [["classes.dex"], ["AndroidManifest.xml"]])
def test_validate_rejects_missing_parts(tmp_path, names):
    with pytest.raises(ApkError):
        validate_apk(make_apk(tmp_path, names))


def test_validate_rejects_missing_tiny_and_not_zip(tmp_path):
    with pytest.raises(ApkError):
        validate_apk(tmp_path / "none.apk")
    tiny = tmp_path / "t.apk"; tiny.write_bytes(b"PK")
    with pytest.raises(ApkError):
        validate_apk(tiny)
    junk = tmp_path / "j.apk"; junk.write_bytes(b"z" * 300_000)
    with pytest.raises(ApkError):
        validate_apk(junk)


def test_summaries():
    assert parse_test_summary("00:01 +3: All tests passed!") == {"passed": 3, "failed": 0, "ran": True, "all_passed": True}
    assert parse_test_summary("00:01 +2 -1: Some tests failed.")["failed"] == 1
    assert parse_test_summary("nothing")["ran"] is False
    t = "  error \u2022 a \u2022 lib/x.dart:1:1 \u2022 c\n   info \u2022 b \u2022 lib/y.dart:1:1 \u2022 d\nwarning \u2022 w \u2022 lib/z.dart:1:1 \u2022 e\n"
    assert parse_analyze_summary(t) == {"errors": 1, "warnings": 1, "infos": 1}
    assert parse_gradle_ids('applicationId = "com.octavera.generated.x"')["package_id"] == "com.octavera.generated.x"


def test_report_success_only_when_everything_passes(tmp_path):
    apk = validate_apk(make_apk(tmp_path, ["AndroidManifest.xml", "classes.dex"]))
    ok = dict(name="A", version="0.1.0", package_id="p", apk=apk, analyze_text="", test_text="00:01 +3: All tests passed!",
              signing="debug key", build_ok=True, now=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert build_report(**ok)["success"] is True
    for patch in ({"apk": None}, {"build_ok": False}, {"test_text": "00:01 +2 -1: Some tests failed."}, {"test_text": ""},
                  {"analyze_text": "error \u2022 a \u2022 lib/x.dart:1:1 \u2022 c"}):
        r = build_report(**{**ok, **patch})
        assert r["success"] is False and r["failure_reasons"]
    assert "SUCCESS" in report_markdown(build_report(**ok))


def test_parse_test_summary_github_reporter():
    from octavera.builder import parse_test_summary
    r = parse_test_summary("::group::x\n\U0001F389 4 tests passed.\n")
    assert r["ran"] and r["passed"] == 4 and r["failed"] == 0
