"""Generic flaw checks for generated projects (all categories). These are static
checks on the generated Dart source. They catch things that analyze and the
basic tests accept but a user would notice: buttons that do nothing, screens
nobody can reach, models nobody uses, streaks computed without dates.
Result: {file path: ["line N: message", ...]} in the same shape as the analyzer
errors, so the normal repair round can fix them."""
from __future__ import annotations

import re

from .generator import pascal, snake

_DEAD = re.compile(r"(onPressed|onTap|onChanged|onLongPress)\s*:\s*(null|\(\s*\)\s*\{\s*\}|\(\s*[a-z_]*\s*\)\s*\{\s*\})\s*[,)]")
_TODO = re.compile(r"//\s*(TODO|FIXME)|UnimplementedError|not implemented", re.I)


def _line(src: str, pos: int) -> int:
    return src.count("\n", 0, pos) + 1


def find_flaws(plan: dict, files: dict[str, str]) -> dict[str, list[str]]:
    flaws: dict[str, list[str]] = {}

    def add(path: str, msg: str) -> None:
        flaws.setdefault(path, []).append(msg)

    screens = {p: s for p, s in files.items() if p.startswith("lib/screens/")}
    for path, src in screens.items():
        for m in _DEAD.finditer(src):
            add(path, f"line {_line(src, m.start())}: dead control: {m.group(1)} does nothing. Give it a real action or remove the control.")
        for m in _TODO.finditer(src):
            add(path, f"line {_line(src, m.start())}: placeholder left in the code. Implement it.")
    if plan.get("category") != "game":
        first = plan["screens"][0]["id"] if plan.get("screens") else None
        alltext = "\n".join(s for p, s in files.items() if p.startswith("lib/") and p != "lib/main.dart")
        for sc in plan.get("screens", []):
            if sc["id"] == first:
                continue
            path = f"lib/screens/{sc['id']}_screen.dart"
            if path in files and f"'/{sc['id']}'" not in alltext and f"{pascal(sc['id'])}Screen(" not in alltext:
                add(f"lib/screens/{first}_screen.dart", f"line 1: screen '{sc['id']}' is never reachable. Add a visible control that opens it with Navigator.pushNamed(context, '/{sc['id']}').")
        for m in plan["architecture"].get("data_models", []):
            cls = pascal(m["name"]) if "name" in m else None
            if not cls:
                continue
            used = any(cls in s for p, s in files.items() if p.startswith("lib/screens/") or p == "lib/store.dart")
            if not used:
                target = next(iter(screens), None)
                if target:
                    add(target, f"line 1: model {cls} is never used by any screen or the store. Use it where it fits.")
        text = "\n".join(files.values())
        if re.search(r"streak", text, re.I) and "DateTime" not in "\n".join(s for p, s in files.items() if p.startswith("lib/") and p != "lib/main.dart"):
            target = next(iter(screens), None)
            if target:
                add(target, "line 1: a streak is shown but no dates are stored. Store a date per completion (DateTime) and count consecutive days.")
    return flaws


def flaw_report(flaws: dict[str, list[str]]) -> str:
    return "\n".join(f"{p}: {m}" for p, ms in flaws.items() for m in ms)
