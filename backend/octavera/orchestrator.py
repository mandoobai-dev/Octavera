"""Live scoring orchestration: the 7 rating managers produce structured
ratings through the provider router; the deterministic engine computes the
score. Plan rule (sec. 5): the final score is computed by code, never by the
AI. Milestone 1 live mode; tests use fake providers and never the network.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from typing import Mapping, Sequence

from .managers import MANAGERS
from .rubric import rubric_text
from .providers.base import AllProvidersUnavailable, ProviderError, ProviderRequest, ProviderRouter
from .scoring import CRITERIA, VETO_REASONS, Evidence, ScoreResult, score_idea

RATING_MANAGERS = tuple(m for m in MANAGERS if m.rates)

# Fixed instruction written by us, never from user data. Each manager gets its
# own role paragraph (plan sec. 3: a unique system prompt per manager).
_INSTRUCTION_TEMPLATE = """You are the {name} of an app factory. {responsibility}

Rate this app idea on each criterion from 0 (worst) to 10 (best):
{criteria}

What the numbers mean:
{rubric}

Rules:
- Answer with JSON only, no other text: {{"ratings": {{"<criterion>": <0-10>, ...all 8...}},
  "evidence": [{{"criterion": "<criterion>", "kind": "verified"|"assumption",
  "source_domain": "", "url": "", "retrieved_on": "YYYY-MM-DD"|null, "excerpt": ""}}],
  "veto_reasons": []}}
- You have no browsing: your knowledge is an assumption, not verified evidence.
  Use kind "verified" only if you can quote a real source you are certain of.
- Veto reasons, when truly needed, come only from: {veto_reasons}.
- Veto is NOT strict (owner ruling): a sensitive permission such as
  microphone, contacts or call log never vetoes an idea by itself. Veto only
  when the idea clearly needs a sensitive capability to do harm.
- Judge the substance of the idea, not how well it is written or how long the text is. You do not see anyone else's rating.
- Rate honestly; do not inflate. The final score is computed by code from your
  ratings, never by you."""


@dataclass(frozen=True)
class ManagerReport:
    manager: str
    ratings: Mapping[str, float]
    evidence: tuple[Evidence, ...]
    veto_reasons: tuple[str, ...]


def instruction_for(manager_key: str, facts: str = "", order: Sequence[str] | None = None) -> str:
    m = next(m for m in MANAGERS if m.key == manager_key)
    weights = dict(CRITERIA)
    keys = list(order) if order and set(order) == set(weights) else [k for k, _ in CRITERIA]
    criteria = "\n".join(f"- {k} (weight {weights[k]} of 100)" for k in keys)
    return _INSTRUCTION_TEMPLATE.format(
        name=m.name_en, responsibility=m.responsibility_en,
        criteria=criteria, rubric=rubric_text(), veto_reasons=", ".join(VETO_REASONS)) + (
        "\n\nResearch facts fetched by code from public sources (retrieval dates and URLs are "
        "recorded by code; you may rely on these, but do not claim demand from them):\n" + facts
        if facts else "")


def parse_report(manager_key: str, text: str) -> ManagerReport:
    """Validate one manager's JSON answer. Anything malformed is a provider
    failure, never a guessed rating."""
    try:
        data = json.loads(text.strip().removeprefix("```json").removeprefix("```").removesuffix("```"))
    except ValueError:
        raise ProviderError(f"{manager_key}: answer was not JSON") from None
    ratings = data.get("ratings")
    if not isinstance(ratings, dict):
        raise ProviderError(f"{manager_key}: no ratings object")
    unknown = set(ratings) - set(dict(CRITERIA))
    missing = set(dict(CRITERIA)) - set(ratings)
    if unknown or missing:
        raise ProviderError(f"{manager_key}: wrong criteria (unknown {sorted(unknown)}, missing {sorted(missing)})")
    clean: dict[str, float] = {}
    for k, v in ratings.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 10:
            raise ProviderError(f"{manager_key}: rating for {k} must be a number 0-10")
        clean[k] = float(v)
    evidence = []
    for e in data.get("evidence", []) or []:
        if not isinstance(e, dict) or e.get("criterion") not in dict(CRITERIA):
            continue
        retrieved = None
        if isinstance(e.get("retrieved_on"), str):
            try:
                retrieved = date.fromisoformat(e["retrieved_on"])
            except ValueError:
                retrieved = None
        evidence.append(Evidence(
            criterion=e["criterion"],
            kind="verified" if e.get("kind") == "verified" else "assumption",
            source_domain=str(e.get("source_domain", ""))[:200],
            url=str(e.get("url", ""))[:500],
            retrieved_on=retrieved,
            excerpt=str(e.get("excerpt", ""))[:500],
        ))
    vetoes = tuple(v for v in (data.get("veto_reasons", []) or []) if v in VETO_REASONS)
    return ManagerReport(manager_key, clean, tuple(evidence), vetoes)


def _retry_nudge(err: object) -> str:
    """The exact validation error goes back to the model (Batch 2), not a generic line."""
    return (f"\nYour previous answer failed strict validation: {str(err)[:300]}. Answer again "
            "with JSON only: all 8 criteria, numbers 0-10, no other text.")


def _valid_report(router: ProviderRouter, key: str, idea_text: str, facts: str = "") -> ManagerReport:
    """One manager, schema-validated JSON with exactly one retry (owner ruling,
    Dec 4): the first invalid answer is re-asked once with a stricter nudge;
    a second invalid answer is a failure, never a guessed rating."""
    from .bias import criteria_order  # Batch 5: each manager sees the criteria in its own repeatable order
    order = criteria_order(key, idea_text)
    instruction = instruction_for(key, facts, order)
    last_error: ProviderError | None = None
    for attempt in range(2):
        resp = router.generate(ProviderRequest(manager=key, idea_text=idea_text,
                                               instruction=instruction))
        try:
            return parse_report(key, resp.text)
        except ProviderError as e:
            last_error = e
            instruction = instruction_for(key, facts, order) + _retry_nudge(e)
    raise last_error or ProviderError(f"{key}: invalid answer")


def run_live_scoring(router: ProviderRouter, idea_text: str,
                     managers: Sequence[str] | None = None) -> tuple[ScoreResult, list[ManagerReport]]:
    """Ask every rating manager, then compute the deterministic score.
    Raises AllProvidersUnavailable when a manager cannot produce a valid
    answer anywhere; there is never a fabricated rating."""
    keys = list(managers) if managers else [m.key for m in RATING_MANAGERS]
    reports: list[ManagerReport] = []
    failures: dict[str, str] = {}
    for key in keys:
        try:
            reports.append(_valid_report(router, key, idea_text))
        except (AllProvidersUnavailable, ProviderError) as e:
            failures[key] = str(e)
    if failures:
        raise AllProvidersUnavailable(failures)
    ratings = {r.manager: r.ratings for r in reports}
    evidence = [e for r in reports for e in r.evidence]
    vetoes = [v for r in reports for v in r.veto_reasons]
    return score_idea(ratings, evidence, vetoes), reports
