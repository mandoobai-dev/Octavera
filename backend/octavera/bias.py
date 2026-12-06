"""Batch 5: checks around the judges. None of this changes the score engine.

- criteria_order: each manager sees the criteria in a different, repeatable
  order (position bias). The order is derived from manager key + idea text, so
  it is random-looking but the same on a re-run, and it is recorded.
- skeptic_round: one extra call BEFORE scoring where a skeptic names up to 3
  fatal flaws without seeing any rating. The raters get them as opinion, not fact.
- bias_checks: after scoring, flags per-manager leniency or harshness, flat
  answers, inflation and high spread. It reports; it never edits a rating."""
from __future__ import annotations

import hashlib
import json
import random
from statistics import mean, pstdev

from .providers.base import AllProvidersUnavailable, ProviderError, ProviderRequest, ProviderRouter
from .scoring import CRITERIA

LENIENT_GAP = 1.5      # a manager's mean this far from the others' mean is flagged
HIGH_SPREAD = 4.0      # one criterion where managers differ by this much (same as the disagreement rule)
INFLATED_MEAN = 8.5    # a manager whose mean is this high is flagged as inflating


def criteria_order(manager: str, idea_text: str) -> list[str]:
    keys = [k for k, _ in CRITERIA]
    seed = int(hashlib.sha1(f"{manager}|{idea_text}".encode("utf-8")).hexdigest()[:12], 16)
    random.Random(seed).shuffle(keys)
    return keys


_SKEPTIC = """You are the Skeptic of an app factory. You have not seen any rating. Name the fatal flaws of this app idea,
the reasons it could fail even if it is built well. Be concrete and short. Do not praise it and do not score it.
Answer with JSON only: {"fatal_flaws": ["<one sentence>", ...]} with 1 to 3 items. If you see none, answer {"fatal_flaws": []}.
Judge the substance, not how well the idea is written."""


def parse_skeptic(text: str) -> list[str]:
    try:
        d = json.loads(text.strip().removeprefix("```json").removeprefix("```").removesuffix("```"))
    except ValueError:
        raise ProviderError("skeptic: answer was not JSON") from None
    items = d.get("fatal_flaws") if isinstance(d, dict) else None
    if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
        raise ProviderError("skeptic: no fatal_flaws list")
    return [" ".join(x.split())[:240] for x in items if x.strip()][:3]


def skeptic_round(router: ProviderRouter, idea_text: str) -> dict:
    """{"flaws": [...], "status": "ok"|"unavailable", "error"?}. Never raises: a missing
    skeptic is recorded and the evaluation goes on without it."""
    try:
        resp = router.generate(ProviderRequest(manager="skeptic", idea_text=idea_text, instruction=_SKEPTIC,
                                               max_output_tokens=500))
        return {"status": "ok", "flaws": parse_skeptic(resp.text), "provider": resp.provider, "model": resp.model}
    except (ProviderError, AllProvidersUnavailable) as e:
        return {"status": "unavailable", "flaws": [], "error": str(e)[:300]}


def skeptic_facts(skeptic: dict) -> str:
    if not skeptic.get("flaws"):
        return ""
    lines = "\n".join(f"- {f}" for f in skeptic["flaws"])
    return ("Skeptic's concerns (an opinion from a model that saw no ratings; not verified, weigh them yourself):\n" + lines)


def bias_checks(reports: list) -> dict:
    """reports: ManagerReport list. Returns flags and numbers; edits nothing."""
    means = {r.manager: round(mean(r.ratings.values()), 2) for r in reports}
    flags: list[dict] = []
    for r in reports:
        others = [m for k, m in means.items() if k != r.manager]
        if others and abs(means[r.manager] - mean(others)) >= LENIENT_GAP:
            kind = "lenient" if means[r.manager] > mean(others) else "harsh"
            flags.append({"manager": r.manager, "flag": kind, "mean": means[r.manager],
                          "others_mean": round(mean(others), 2)})
        if len(set(r.ratings.values())) == 1:
            flags.append({"manager": r.manager, "flag": "flat", "detail": "all criteria got the same rating"})
        if means[r.manager] >= INFLATED_MEAN:
            flags.append({"manager": r.manager, "flag": "inflated", "mean": means[r.manager]})
    spread = {}
    for key, _w in CRITERIA:
        vals = [r.ratings[key] for r in reports]
        spread[key] = round(max(vals) - min(vals), 1) if vals else 0.0
    high = [k for k, v in spread.items() if v >= HIGH_SPREAD]
    sd = round(mean(pstdev([r.ratings[k] for r in reports]) for k, _ in CRITERIA), 2) if len(reports) > 1 else 0.0
    return {"manager_means": means, "spread": spread, "high_spread": high, "mean_std": sd, "flags": flags}
