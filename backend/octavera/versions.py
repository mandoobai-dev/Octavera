"""M6: immutable project versions on disk. A version is never overwritten:
new work always becomes a new version. Every stored file is checksummed and
re-checked on read."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

_ID = re.compile(r"^[a-z0-9][a-z0-9_\-]{0,63}$")
_VER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
KINDS = ("apk", "source", "report")


class VersionError(Exception):
    pass


def bump(version: str, part: str = "patch") -> str:
    m = _VER.match(version)
    if not m:
        raise VersionError(f"bad version: {version}")
    a, b, c = map(int, m.groups())
    if part == "major":
        return f"{a + 1}.0.0"
    if part == "minor":
        return f"{a}.{b + 1}.0"
    if part == "patch":
        return f"{a}.{b}.{c + 1}"
    raise VersionError(f"bad part: {part}")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class VersionStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _dir(self, project_id: str) -> Path:
        if not _ID.match(project_id):
            raise VersionError("bad project id")
        return self.root / project_id

    def list(self, project_id: str) -> list[dict]:
        idx = self._dir(project_id) / "index.json"
        return json.loads(idx.read_text(encoding="utf-8")) if idx.is_file() else []

    def get(self, project_id: str, version: str) -> dict:
        if not _VER.match(version):
            raise VersionError("bad version")
        for e in self.list(project_id):
            if e["version"] == version:
                return e
        raise VersionError("version not found")

    def latest(self, project_id: str) -> dict | None:
        entries = self.list(project_id)
        return max(entries, key=lambda e: tuple(map(int, e["version"].split(".")))) if entries else None

    def add(self, project_id: str, version: str, *, source_zip: Path | None = None, apk: Path | None = None,
            report: Path | None = None, note: str = "", parent: str | None = None) -> dict:
        if not _VER.match(version):
            raise VersionError("bad version")
        d = self._dir(project_id)
        entries = self.list(project_id)
        if any(e["version"] == version for e in entries):
            raise VersionError(f"version {version} already exists; versions are never overwritten")
        if parent is not None and not any(e["version"] == parent for e in entries):
            raise VersionError(f"parent {parent} not found")
        vdir = d / version
        vdir.mkdir(parents=True, exist_ok=False)
        files = {}
        try:
            for kind, src in (("source", source_zip), ("apk", apk), ("report", report)):
                if src is None:
                    continue
                src = Path(src)
                if not src.is_file():
                    raise VersionError(f"{kind} file missing: {src.name}")
                dest = vdir / src.name
                shutil.copyfile(src, dest)
                files[kind] = {"name": src.name, "size_bytes": dest.stat().st_size, "sha256": _sha(dest)}
        except Exception:
            shutil.rmtree(vdir, ignore_errors=True)
            raise
        entry = {"version": version, "parent": parent, "note": note, "files": files,
                 "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")}
        entries.append(entry)
        (d / "index.json").write_text(json.dumps(entries, indent=2), encoding="utf-8")
        return entry

    def file_path(self, project_id: str, version: str, kind: str) -> tuple[Path, dict]:
        """Resolve a stored file and verify its checksum before handing it out."""
        if kind not in KINDS:
            raise VersionError("kind must be one of apk, source, report")
        info = self.get(project_id, version)["files"].get(kind)
        if not info:
            raise VersionError(f"this version has no {kind} file")
        p = self._dir(project_id) / version / info["name"]
        if not p.is_file() or _sha(p) != info["sha256"]:
            raise VersionError("stored file is missing or does not match its checksum")
        return p, info
