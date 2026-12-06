"""Batch 2: the generate, analyze, repair loop with a hard cap and a stop rule.

Pure logic: the caller passes in `analyze` (runs the real analyzer and returns
(errors by file, flaws by file, raw output)), `repair` (one repair round,
returns the changed paths) and `write` (writes files to disk). Nothing here
calls a model or the analyzer itself, so it is testable without either.

Stop rules, each recorded as the round's `stop` reason:
  clean          no errors and no flaws
  cap            max rounds reached
  repeated       the same set of errors came back after a repair (the model is not fixing it)
  nothing_changed the repair round changed no file
"""
from __future__ import annotations

from typing import Callable

MAX_ROUNDS = 3  # analysis rounds: the first plus up to 2 repair rounds


def _signature(errs: dict[str, list[str]], flaws: dict[str, list[str]]) -> tuple:
    return tuple(sorted((k, tuple(sorted(v))) for k, v in {**{("e", a): b for a, b in errs.items()},
                                                          **{("f", a): b for a, b in flaws.items()}}.items()))


def run_repair_loop(analyze: Callable[[], tuple[dict, dict, str]],
                    repair: Callable[[str, dict], list[str]],
                    write: Callable[[], None],
                    max_rounds: int = MAX_ROUNDS) -> list[dict]:
    """Returns one record per analysis round. The last record's `stop` says why it ended."""
    rounds: list[dict] = []
    seen: list[tuple] = []
    for n in range(max_rounds):
        errs, flaws, out = analyze()
        sig = _signature(errs, flaws)
        rec = {"round": n, "error_files": {k: len(v) for k, v in errs.items()},
               "flaws": {k: v for k, v in flaws.items()}, "stop": None}
        rounds.append(rec)
        if not errs and not flaws:
            rec["stop"] = "clean"
            break
        if sig in seen:
            rec["stop"] = "repeated"
            break
        seen.append(sig)
        if n == max_rounds - 1:
            rec["stop"] = "cap"
            break
        changed = repair(out, flaws)
        rec["repaired"] = list(changed)
        if not changed:
            rec["stop"] = "nothing_changed"
            break
        write()
    return rounds


import re as _re

_BLOCK = _re.compile(r"EXCEPTION CAUGHT BY[^\n]*\n(.*?)(?=\n\u2550{5,}|\Z)", _re.S)
_PKG_REF = _re.compile(r"package:[A-Za-z0-9_]+/(screens/[A-Za-z0-9_]+\.dart)[ :]+(\d+)")
_LIB_REF = _re.compile(r"(lib/screens/[A-Za-z0-9_]+\.dart)[: ]+(\d+)")
_TEST_FAIL = _re.compile(r"^\s*\d+:\d+\s+\+\d+(?: ~\d+)? -\d+: (.+?)\s*\[E\]", _re.M)


def parse_test_failures(text: str) -> dict[str, list[str]]:
    """flutter test output -> {lib/screens/x_screen.dart: ["test failure: first line of the exception, at line N"]}.
    Only failures whose stack points into a generated screen file are returned; the
    caller repairs those files. Text only: this never runs anything."""
    out: dict[str, list[str]] = {}
    for m in _BLOCK.finditer(text or ""):
        block = m.group(1)
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        msg = " ".join(lines[:2])[:260] or "exception"
        ref = _PKG_REF.search(block)
        path = line = None
        if ref:
            path, line = "lib/" + ref.group(1), ref.group(2)
        else:
            ref = _LIB_REF.search(block)
            if ref:
                path, line = ref.group(1), ref.group(2)
        if path:
            out.setdefault(path, [])
            entry = f"test failure at line {line}: {msg}"
            if entry not in out[path]:
                out[path].append(entry)
    return out
