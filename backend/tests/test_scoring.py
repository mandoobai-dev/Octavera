from datetime import date, timedelta

import pytest

from octavera.scoring import (BAND_EXCEPTIONAL, CRITERIA, WEIGHTS, Evidence, ScoringError, combine_ratings,
                              criterion_points, evidence_confidence, score_idea)

TODAY = date(2026, 12, 4)


def uniform(v):
    return {k: v for k, _ in CRITERIA}


def test_weights_match_plan():
    assert [w for _, w in CRITERIA] == [15, 15, 15, 15, 10, 10, 10, 10]
    assert sum(WEIGHTS.values()) == 100


def test_all_tens_is_100_and_all_zero_is_0():
    assert score_idea({"a": uniform(10)}, today=TODAY).overall == 100
    assert score_idea({"a": uniform(0)}, today=TODAY).overall == 0


def test_points_are_normalized_rating_times_weight():
    p = criterion_points(uniform(5))
    assert p["problem_importance"] == 7.5 and p["scalability"] == 5.0


def test_median_resists_one_outlier():
    m = {"a": uniform(7), "b": uniform(7), "c": uniform(1)}
    assert combine_ratings(m) == uniform(7)


def test_known_example_sums_to_72():
    r = {"problem_importance": 8, "audience_potential": 7.34, "differentiation": 6, "monetization": 6.67,
         "development_simplicity": 8, "free_feasibility": 9, "viral_potential": 6, "scalability": 7}
    res = score_idea({"a": r}, today=TODAY)
    assert res.overall == 72
    assert sum(res.points.values()) == pytest.approx(72, abs=0.1)


@pytest.mark.parametrize("bad", [-1, 11, float("nan"), True, "7"])
def test_invalid_rating_rejected(bad):
    r = uniform(5)
    r["scalability"] = bad
    with pytest.raises(ScoringError):
        score_idea({"a": r}, today=TODAY)


def test_missing_and_unknown_criteria_rejected():
    r = uniform(5)
    del r["scalability"]
    with pytest.raises(ScoringError):
        score_idea({"a": r}, today=TODAY)
    r = uniform(5)
    r["bonus"] = 5
    with pytest.raises(ScoringError):
        score_idea({"a": r}, today=TODAY)
    with pytest.raises(ScoringError):
        score_idea({}, today=TODAY)


def ev(crit, days=1, domain="a.org", kind="verified", url="https://a.org/x", excerpt="quote"):
    return Evidence(crit, kind, domain, url, TODAY - timedelta(days=days), excerpt)


def test_no_evidence_means_zero_confidence():
    assert evidence_confidence([], TODAY) == 0


def test_assumptions_and_incomplete_records_do_not_count():
    items = [ev("monetization", kind="assumption"), ev("monetization", url=""), ev("monetization", excerpt="")]
    assert evidence_confidence(items, TODAY) == 0


def test_fresh_verified_counts_80_percent_of_weight():
    assert evidence_confidence([ev("problem_importance")], TODAY) == 12  # 15 * 0.8


def test_two_independent_sources_count_full_weight():
    items = [ev("problem_importance", domain="a.org"), ev("problem_importance", domain="b.org")]
    assert evidence_confidence(items, TODAY) == 15


def test_same_domain_twice_is_not_corroboration():
    items = [ev("problem_importance", domain="a.org"), ev("problem_importance", domain="a.org")]
    assert evidence_confidence(items, TODAY) == 12


def test_stale_halves_and_too_old_is_ignored():
    assert evidence_confidence([ev("problem_importance", days=20)], TODAY) == 6  # 15 * 0.4
    assert evidence_confidence([ev("problem_importance", days=40)], TODAY) == 0
    assert evidence_confidence([ev("problem_importance", days=-1)], TODAY) == 0  # future date is invalid


def test_full_evidence_gives_100():
    items = [ev(k, domain=d) for k, _ in CRITERIA for d in ("a.org", "b.org")]
    assert evidence_confidence(items, TODAY) == 100


def test_unknown_evidence_criterion_rejected():
    with pytest.raises(ScoringError):
        evidence_confidence([ev("nope")], TODAY)


def test_exceptional_capped_without_evidence():
    res = score_idea({"a": uniform(9.5)}, today=TODAY)
    assert res.overall >= BAND_EXCEPTIONAL
    assert res.band == "strong" and "capped_to_strong_low_evidence" in res.notes


def test_exceptional_allowed_with_evidence():
    items = [ev(k, domain=d) for k, _ in CRITERIA for d in ("a.org", "b.org")]
    assert score_idea({"a": uniform(9.5)}, items, today=TODAY).band == "exceptional"


@pytest.mark.parametrize("rating,band", [(7.0, "strong"), (5.0, "good"), (4.9, "postpone")])
def test_bands(rating, band):
    assert score_idea({"a": uniform(rating)}, today=TODAY).band == band


def test_veto_overrides_a_perfect_score():
    items = [ev(k, domain=d) for k, _ in CRITERIA for d in ("a.org", "b.org")]
    res = score_idea({"a": uniform(10)}, items, ["requires_paid_service"], today=TODAY)
    assert res.overall == 100 and res.band == "vetoed" and res.vetoed


def test_unknown_veto_reason_rejected():
    with pytest.raises(ScoringError):
        score_idea({"a": uniform(5)}, veto_reasons=["boring"], today=TODAY)


def test_strengths_and_weaknesses():
    r = uniform(5)
    r["free_feasibility"] = 10
    r["monetization"] = 0
    res = score_idea({"a": r}, today=TODAY)
    assert res.strengths[0] == "free_feasibility" and res.weaknesses[0] == "monetization"


def test_deterministic():
    r = {"a": uniform(6.3), "b": uniform(7.1)}
    assert score_idea(r, today=TODAY) == score_idea(r, today=TODAY)
