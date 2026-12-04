"""M7: automatic project improvement. After version 0.1.0 passes analysis,
Octavera reviews its own project (plan, user stories, analyzer notes, flaw
list) and proposes up to 3 small improvements. Each one rewrites ONE file
through the same validators as first-time generation. The caller re-runs
flutter analyze and keeps the improved project as version 0.1.1 only if it is
still free of analyzer errors; otherwise 0.1.0 stays. Nothing is overwritten:
the baseline is kept for the version store."""
from __future__ import annotations

import json
import re

from .generator import GenerationError, pascal, validate_screen
from .providers.base import AllProvidersUnavailable, ProviderError, ProviderRequest, ProviderRouter
from .versions import bump

MAX_IMPROVEMENTS = 3

_PROPOSE = """You are the Product Director reviewing a finished first version of a small Android app.
Propose at most 3 improvements that add real user value. Each one changes exactly ONE existing file.
Work in this order: (1) a user story that is missing or only partly done in the screens, (2) a weak spot from the list below, (3) a layout or wording fix.
Do NOT propose lint cleanups, unused imports, const keywords or formatting. No new screens, no new packages, no new files.
Each change must be visible to the user (a new control, a state, a check, a message) and say what the user will see.
Allowed files: {files}.
Answer with JSON only: {{"improvements": [{{"file": "<one allowed file>", "change": "<one or two sentences>"}}]}}
User stories: {stories}
What each screen file contains (outline): {outline}
Weak spots found by code checks: {notes}"""

_APPLY = """You are the Development Director. Improve this Flutter screen file with the change below, and keep everything else working.
Change: {change}
Same class and constructor. Keep every existing route, store call and model use. No dart:io, no File or Directory.
Allowed imports only: package:flutter/material.dart, dart:async (Timer for timers), dart:convert, dart:math, package:{pkg}/store.dart, package:{pkg}/models/<file>.dart{extra}.
Model classes have only a const constructor with named required fields, toJson() and Model.fromJson(map). Import only what you use.
Answer with the full Dart source only, no markdown.
Current source:
{src}"""


def improvable_files(plan: dict, files: dict[str, str]) -> list[str]:
    """Screens only for apps; games improve their Flame file's look and HUD only,
    never the rules file, because the tests are written against the rules."""
    if plan.get("category") == "game":
        return [p for p in ("lib/game/app_game.dart",) if p in files]
    return sorted(p for p in files if p.startswith("lib/screens/") and p.endswith("_screen.dart"))


_LINT = re.compile(r"\b(unused|const\b|prefer_|lint|formatting|trailing comma|deprecated)", re.I)


def screen_outline(files: dict[str, str], allowed: list[str]) -> str:
    """Short digest per screen: visible text literals, so the model can see which stories are covered."""
    out = []
    for p in allowed:
        lits = []
        for m in re.finditer(r"Text\(\s*'([^'$]{2,40})'", files[p]):
            if m.group(1) not in lits:
                lits.append(m.group(1))
        out.append(f"{p.split('/')[-1]}: " + (", ".join(lits[:12]) or "no visible text"))
    return " | ".join(out)[:1500]


def weak_spots(files: dict[str, str], allowed: list[str]) -> str:
    """Code-side checks for missing states: empty list, input validation, feedback after actions."""
    found = []
    for p in allowed:
        src = files[p]
        n = p.split("/")[-1]
        if ("ListView" in src or "GridView" in src) and not re.search(r"isEmpty|isNotEmpty|length\s*==\s*0", src):
            found.append(f"{n}: list with no empty state")
        if "TextField" in src and not re.search(r"trim\(\)|isEmpty|validator|errorText", src):
            found.append(f"{n}: text input is not checked")
        if re.search(r"onPressed|onTap", src) and "SnackBar" not in src and "showDialog" not in src:
            found.append(f"{n}: actions give no feedback message")
        if "Tooltip" not in src and "semanticLabel" not in src and "Semantics" not in src:
            found.append(f"{n}: no accessibility labels")
    return "; ".join(found)[:1000]


def _json(text: str) -> dict:
    t = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    if not t.startswith("{") and "{" in t and "}" in t:
        t = t[t.index("{"):t.rindex("}") + 1]
    try:
        d = json.loads(t)
    except ValueError:
        raise ProviderError("improve: answer was not JSON") from None
    if not isinstance(d, dict):
        raise ProviderError("improve: answer was not an object")
    return d


def propose(router: ProviderRouter, plan: dict, files: dict[str, str], notes: str) -> list[dict]:
    allowed = improvable_files(plan, files)
    if not allowed:
        return []
    instr = _PROPOSE.format(files=", ".join(allowed), stories="; ".join(s["i_want"] for s in plan.get("user_stories", []))[:1200],
                            outline=screen_outline(files, allowed),
                            notes=(weak_spots(files, allowed) + " " + notes)[:1500].strip() or "none")
    for _ in range(3):
        try:
            resp = router.generate(ProviderRequest(manager="business", idea_text=f"{plan['name']}: {plan['prd']['summary']}"[:900],
                                                   instruction=instr, max_output_tokens=1500))
            items = _json(resp.text).get("improvements")
            if not isinstance(items, list):
                raise ProviderError("improve: no list")
            out = []
            for it in items[:MAX_IMPROVEMENTS]:
                if (isinstance(it, dict) and it.get("file") in allowed and isinstance(it.get("change"), str)
                        and 10 <= len(it["change"].strip()) <= 400 and not _LINT.search(it["change"])):
                    out.append({"file": it["file"], "change": " ".join(it["change"].split())})
            if out:
                return out
            instr += "\nYour previous answer had no valid improvement. Use only the allowed files."
        except (ProviderError, AllProvidersUnavailable) as e:
            instr += f"\nYour previous answer was invalid ({e}). JSON only."
    return []


def apply(router: ProviderRouter, plan: dict, files: dict[str, str], pkg: str, items: list[dict]) -> tuple[dict[str, str], list[dict]]:
    """Return (new files, changelog). A rejected rewrite is skipped, never forced."""
    from .gamegen import validate_app_game
    deps = plan["architecture"]["dependencies"]
    extra = "".join(f", package:{d}/{d}.dart" for d in deps if d != "shared_preferences")
    new = dict(files)
    log = []
    for it in items:
        path = it["file"]
        try:
            if path == "lib/game/app_game.dart":
                instr = ("Improve this Flame game file with the change below. Same class AppGame, same constructor and the same use of GameLogic. "
                         f"Change: {it['change']}\nAnswer with the full Dart source only, no markdown.\nCurrent source:\n{new[path]}")
            else:
                instr = _APPLY.format(change=it["change"], pkg=pkg, extra=extra, src=new[path])
            resp = router.generate(ProviderRequest(manager="development", idea_text=f"{plan['name']}: improve {path}"[:900],
                                                   instruction=instr, max_output_tokens=8000))
            if path == "lib/game/app_game.dart":
                new[path] = validate_app_game(resp.text, pkg)
            else:
                cls = pascal(path.split("/")[-1].removesuffix("_screen.dart")) + "Screen"
                new[path] = validate_screen(resp.text, cls, pkg, deps)
            log.append({"file": path, "change": it["change"], "applied": True})
        except (GenerationError, ProviderError, AllProvidersUnavailable) as e:
            log.append({"file": path, "change": it["change"], "applied": False, "reason": str(e)[:200]})
    return new, log


def bump_pubspec(pubspec: str) -> tuple[str, str]:
    """0.1.0+1 -> 0.1.1+2. Returns (new text, new semantic version)."""
    m = re.search(r"^version:\s*(\d+\.\d+\.\d+)\+(\d+)\s*$", pubspec, re.M)
    if not m:
        raise GenerationError("pubspec has no version line")
    v = bump(m.group(1), "patch")
    return pubspec[:m.start()] + f"version: {v}+{int(m.group(2)) + 1}" + pubspec[m.end():], v
