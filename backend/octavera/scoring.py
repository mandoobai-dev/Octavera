"""Deterministic idea scoring.

Plan references: docs/PLAN_AR.md sec. 3, docs/MASTER_SPEC_EN.md sec. 5.
The final score is computed here, never stated by an AI. Managers only give
ratings. Evidence is stored and scored separately from opinions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from statistics import median
from typing import Iterable, Mapping, Sequence

# (key, weight). Order and weights from the plan; they sum to 100.
CRITERIA: tuple[tuple[str, int], ...] = (
    ("problem_importance", 15),
    ("audience_potential", 15),
    ("differentiation", 15),
    ("monetization", 15),
    ("development_simplicity", 10),
    ("free_feasibility", 10),
    ("viral_potential", 10),
    ("scalability", 10),
)
WEIGHTS: dict[str, int] = dict(CRITERIA)
assert sum(WEIGHTS.values()) == 100

RATING_MIN, RATING_MAX = 0.0, 10.0

# Band thresholds. The plan lists four bands but its numeric cut-offs are
# garbled in the pasted text. 85/70/50 were confirmed by the owner for the
# earlier Council build and are reused here (logged as an open point).
BAND_EXCEPTIONAL, BAND_STRONG, BAND_GOOD = 85, 70, 50
EXCEPTIONAL_MIN_EVIDENCE = 60  # "no 95 on assumptions": capped to strong below this

BANDS = {
    "exceptional": {"en": "Exceptional idea: build first", "ar": "فكرة استثنائية – أولوية التنفيذ"},
    "strong": {"en": "Strong idea: candidate for development", "ar": "فكرة قوية – مرشحة للتطوير"},
    "good": {"en": "Good idea: needs improvement", "ar": "فكرة جيدة – تحتاج تحسيناً"},
    "postpone": {"en": "Postpone or reject", "ar": "تُؤجل أو تُرفض"},
    "vetoed": {"en": "Rejected by mandatory veto", "ar": "مرفوضة بحق الرفض الإجباري"},
}

# Mandatory veto reasons (plan sec. 3, Arabic: illegal, needs paid service that
# cannot be provided free, serious security flaw; spec sec. 5: CEO rejection
# when critical requirements fail).
VETO_REASONS = ("illegal", "requires_paid_service", "serious_security_flaw", "critical_requirement_failed")

# Owner ruling, Dec 4 2026: veto triggers stay NON-STRICT. A sensitive
# Android permission (microphone, contacts, call log, ...) never vetoes an
# idea by itself; a legitimate voice recorder or contacts app must pass.
# Veto applies only when the idea clearly needs the sensitive capability to
# do harm. This guides manager prompts in Milestone 2; the scoring engine
# itself only consumes the reason list above.
VETO_POLICY = "non_strict_sensitive_permissions"


class ScoringError(ValueError):
    pass


def _validate_ratings(ratings: Mapping[str, float]) -> None:
    missing = [k for k in WEIGHTS if k not in ratings]
    if missing:
        raise ScoringError(f"missing criteria: {', '.join(missing)}")
    extra = [k for k in ratings if k not in WEIGHTS]
    if extra:
        raise ScoringError(f"unknown criteria: {', '.join(extra)}")
    for k, v in ratings.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ScoringError(f"rating for {k} is not a number")
        if not (RATING_MIN <= v <= RATING_MAX) or v != v:
            raise ScoringError(f"rating for {k} must be between 0 and 10")


def combine_ratings(manager_ratings: Mapping[str, Mapping[str, float]]) -> dict[str, float]:
    """Median of the managers' 0-10 ratings per criterion (robust to one outlier)."""
    if not manager_ratings:
        raise ScoringError("no manager ratings")
    for ratings in manager_ratings.values():
        _validate_ratings(ratings)
    return {k: float(median(r[k] for r in manager_ratings.values())) for k in WEIGHTS}


def criterion_points(combined: Mapping[str, float]) -> dict[str, float]:
    """Normalized rating (0-1) times the criterion weight."""
    _validate_ratings(combined)
    return {k: round(combined[k] / RATING_MAX * WEIGHTS[k], 2) for k in WEIGHTS}


# ----------------------------- evidence -----------------------------------

@dataclass(frozen=True)
class Evidence:
    """One piece of evidence for one criterion.

    kind: "verified" (has a source URL, retrieval date and quoted excerpt) or
    "assumption" (opinion or estimate, never counted as evidence).
    """
    criterion: str
    kind: str
    source_domain: str = ""
    url: str = ""
    retrieved_on: date | None = None
    excerpt: str = ""


FRESH_DAYS, STALE_DAYS = 7, 30


def _strength(items: Sequence[Evidence], today: date) -> float:
    """0..1 strength of the evidence for one criterion."""
    good: list[tuple[str, bool]] = []
    for e in items:
        if e.kind != "verified" or not (e.url and e.excerpt and e.retrieved_on):
            continue  # incomplete records are treated as assumptions
        age = (today - e.retrieved_on).days
        if age < 0 or age > STALE_DAYS:
            continue
        good.append((e.source_domain or e.url, age <= FRESH_DAYS))
    if not good:
        return 0.0
    base = 0.8 if any(fresh for _, fresh in good) else 0.4
    if len({d for d, _ in good}) >= 2:  # corroborated by an independent source
        base = 1.0 if any(fresh for _, fresh in good) else 0.6
    return base


def evidence_confidence(evidence: Iterable[Evidence], today: date) -> int:
    """Evidence Confidence, 0-100. Weighted by the criterion weights.

    With no verified evidence the score is 0: confidence drops instead of
    inventing numbers (plan sec. 4).
    """
    by_crit: dict[str, list[Evidence]] = {k: [] for k in WEIGHTS}
    for e in evidence:
        if e.criterion not in WEIGHTS:
            raise ScoringError(f"unknown criterion in evidence: {e.criterion}")
        by_crit[e.criterion].append(e)
    total = sum(WEIGHTS[k] * _strength(v, today) for k, v in by_crit.items())
    return int(round(total))


# ------------------------------- result ------------------------------------

@dataclass(frozen=True)
class ScoreResult:
    overall: int
    band: str
    points: dict[str, float]
    combined_ratings: dict[str, float]
    evidence_confidence: int
    veto_reasons: tuple[str, ...] = ()
    strengths: tuple[str, ...] = ()
    weaknesses: tuple[str, ...] = ()
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def vetoed(self) -> bool:
        return bool(self.veto_reasons)


def band_for(score: int, confidence: int) -> tuple[str, str | None]:
    if score >= BAND_EXCEPTIONAL:
        if confidence >= EXCEPTIONAL_MIN_EVIDENCE:
            return "exceptional", None
        return "strong", "capped_to_strong_low_evidence"
    if score >= BAND_STRONG:
        return "strong", None
    if score >= BAND_GOOD:
        return "good", None
    return "postpone", None


def score_idea(
    manager_ratings: Mapping[str, Mapping[str, float]],
    evidence: Iterable[Evidence] = (),
    veto_reasons: Iterable[str] = (),
    today: date | None = None,
) -> ScoreResult:
    today = today or date.today()
    vetoes = tuple(dict.fromkeys(veto_reasons))
    for v in vetoes:
        if v not in VETO_REASONS:
            raise ScoringError(f"unknown veto reason: {v}")
    combined = combine_ratings(manager_ratings)
    points = criterion_points(combined)
    overall = int(round(sum(points.values())))
    confidence = evidence_confidence(list(evidence), today)
    notes: list[str] = []
    if vetoes:
        band = "vetoed"  # a veto holds whatever the number is
    else:
        band, note = band_for(overall, confidence)
        if note:
            notes.append(note)
    ratio = {k: points[k] / WEIGHTS[k] for k in WEIGHTS}
    ordered = sorted(WEIGHTS, key=lambda k: (-ratio[k], k))
    return ScoreResult(
        overall=overall,
        band=band,
        points=points,
        combined_ratings=combined,
        evidence_confidence=confidence,
        veto_reasons=vetoes,
        strengths=tuple(ordered[:2]),
        weaknesses=tuple(sorted(WEIGHTS, key=lambda k: (ratio[k], k))[:2]),
        notes=tuple(notes),
    )
