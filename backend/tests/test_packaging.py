import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from octavera.api import app
from octavera.packaging import PackagingError, build_source_zip, dependency_manifest, is_excluded, verify_zip
from octavera.versions import VersionError, VersionStore, bump

META = {"app_name": "Demo", "version": "0.1.0+1", "package_id": "com.x.demo"}


def make_project(tmp_path):
    p = tmp_path / "demo"
    (p / "lib").mkdir(parents=True)
    (p / "build" / "app").mkdir(parents=True)
    (p / ".dart_tool").mkdir()
    (p / "android").mkdir()
    (p / "pubspec.yaml").write_text("name: demo\nversion: 0.1.0+1\n")
    (p / "pubspec.lock").write_text('packages:\n  intl:\n    dependency: "direct main"\n    source: hosted\n    version: "0.19.0"\n')
    (p / "lib" / "main.dart").write_text("void main() {}\n")
    (p / "build" / "app" / "x.apk").write_bytes(b"junk")
    (p / ".dart_tool" / "cache").write_text("c")
    (p / "android" / "key.properties").write_text("storePassword=abc\n")
    (p / "android" / "release.jks").write_bytes(b"\x00key")
    (p / ".env").write_text("A=b\n")
    return p


def test_exclusions():
    assert is_excluded("build/app/x") and is_excluded(".dart_tool/a") and is_excluded("android/key.properties")
    assert is_excluded("a/b/release.jks") and is_excluded(".env.local") and not is_excluded("lib/main.dart")


def test_zip_excludes_and_verifies(tmp_path):
    p = make_project(tmp_path)
    info = build_source_zip(p, tmp_path / "o.zip", META, "# report\n", "4 tests passed")
    names = zipfile.ZipFile(info["path"]).namelist()
    assert "demo/lib/main.dart" in names and "demo/CHECKSUMS.txt" in names and "demo/README.md" in names
    assert not any(x for x in names if "build/" in x or ".dart_tool" in x or ".jks" in x or "key.properties" in x or ".env" in x)
    assert verify_zip(info["path"]) == []
    assert json.loads(zipfile.ZipFile(info["path"]).read("demo/METADATA.json"))["package_id"] == "com.x.demo"


def test_zip_is_deterministic(tmp_path):
    p = make_project(tmp_path)
    a = build_source_zip(p, tmp_path / "a.zip", META)
    b = build_source_zip(p, tmp_path / "b.zip", META)
    assert a["sha256"] == b["sha256"]


def test_zip_refuses_secrets(tmp_path):
    p = make_project(tmp_path)
    (p / "lib" / "k.dart").write_text("const k = 'AIza" + "A" * 35 + "';\n")
    with pytest.raises(PackagingError):
        build_source_zip(p, tmp_path / "o.zip", META)
    assert not (tmp_path / "o.zip").exists()


def test_zip_tamper_detected(tmp_path):
    p = make_project(tmp_path)
    info = build_source_zip(p, tmp_path / "o.zip", META)
    src = zipfile.ZipFile(info["path"])
    with zipfile.ZipFile(tmp_path / "t.zip", "w") as z:
        for n in src.namelist():
            z.writestr(n, b"changed" if n.endswith("main.dart") else src.read(n))
    assert any("mismatch" in x for x in verify_zip(tmp_path / "t.zip"))


def test_dependency_manifest():
    assert "| intl | 0.19.0 | hosted |" in dependency_manifest('packages:\n  intl:\n    source: hosted\n    version: "0.19.0"\n')
    assert "not pinned" in dependency_manifest("")


def test_not_a_project(tmp_path):
    with pytest.raises(PackagingError):
        build_source_zip(tmp_path, tmp_path / "o.zip", META)


def test_bump():
    assert bump("0.1.0") == "0.1.1" and bump("0.1.9", "minor") == "0.2.0" and bump("1.2.3", "major") == "2.0.0"
    with pytest.raises(VersionError):
        bump("1.2")


def files(tmp_path, tag):
    z = tmp_path / f"{tag}.zip"
    z.write_bytes(b"zip" + tag.encode())
    a = tmp_path / f"{tag}.apk"
    a.write_bytes(b"apk" + tag.encode())
    return z, a


def test_versions_never_overwrite(tmp_path):
    s = VersionStore(tmp_path / "store")
    z, a = files(tmp_path, "one")
    e = s.add("demo", "0.1.0", source_zip=z, apk=a, note="first")
    assert e["files"]["apk"]["sha256"]
    z2, a2 = files(tmp_path, "two")
    with pytest.raises(VersionError):
        s.add("demo", "0.1.0", source_zip=z2, apk=a2)
    s.add("demo", "0.1.1", source_zip=z2, apk=a2, parent="0.1.0")
    assert [v["version"] for v in s.list("demo")] == ["0.1.0", "0.1.1"]
    assert s.latest("demo")["version"] == "0.1.1"
    assert s.file_path("demo", "0.1.0", "apk")[0].read_bytes() == b"apkone"
    with pytest.raises(VersionError):
        s.add("demo", "0.2.0", source_zip=z2, parent="9.9.9")
    assert not (tmp_path / "store" / "demo" / "0.2.0").exists()


def test_versions_detect_tampering_and_bad_ids(tmp_path):
    s = VersionStore(tmp_path / "store")
    z, a = files(tmp_path, "one")
    s.add("demo", "0.1.0", source_zip=z, apk=a)
    (tmp_path / "store" / "demo" / "0.1.0" / "one.apk").write_bytes(b"evil")
    with pytest.raises(VersionError):
        s.file_path("demo", "0.1.0", "apk")
    for bad in ("../x", "A b", ""):
        with pytest.raises(VersionError):
            s.list(bad)


def test_download_api(tmp_path, monkeypatch):
    monkeypatch.setenv("OCTAVERA_DATA_DIR", str(tmp_path))
    s = VersionStore(tmp_path / "projects")
    z, a = files(tmp_path, "one")
    e = s.add("demo", "0.1.0", source_zip=z, apk=a)
    c = TestClient(app)
    assert c.get("/api/v1/projects/demo/versions").json()["versions"][0]["version"] == "0.1.0"
    r = c.get("/api/v1/projects/demo/versions/0.1.0/download/apk")
    assert r.status_code == 200 and r.content == b"apkone" and r.headers["x-octavera-sha256"] == e["files"]["apk"]["sha256"]
    assert c.get("/api/v1/projects/demo/versions/0.1.0/download/report").status_code == 404
    assert c.get("/api/v1/projects/demo/versions/0.9.0/download/apk").status_code == 404
    assert c.get("/api/v1/projects/demo/versions/0.1.0/download/exe").status_code == 422
    assert c.get("/api/v1/projects/..%2Fx/versions").status_code in (404, 422)
