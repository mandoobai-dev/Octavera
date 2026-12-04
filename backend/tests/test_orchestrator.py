"""Live orchestration with fake providers: no network, ever."""
import pytest

from octavera.orchestrator import (RATING_MANAGERS, instruction_for, parse_report,
                                   run_live_scoring)
from octavera.providers.base import (OutboundGuard, ProviderError, ProviderRequest,
                                     ProviderResponse, ProviderRouter)


def fake_router(payload_by_manager: dict[str, str] | None = None, payload: str = "{}") -> ProviderRouter:
    class Fake:
        name = "fake"

        def generate(self, request: ProviderRequest, timeout_s: float):
            return ProviderResponse("fake", "m", (payload_by_manager or {}).get(request.manager, payload), 1, 1)

    return ProviderRouter(providers=[Fake()], guard=OutboundGuard(), retries=0)


RATINGS = {k: 8 for k, _ in [
    ("problem_importance", 15), ("audience_potential", 15), ("differentiation", 15),
    ("monetization", 15), ("development_simplicity", 10), ("free_feasibility", 10),
    ("viral_potential", 10), ("scalability", 10)]}
import json
GOOD = json.dumps({"ratings": RATINGS, "evidence": [], "veto_reasons": []})


def test_seven_rating_managers_ceo_does_not_rate():
    assert len(RATING_MANAGERS) == 7
    assert all(m.key != "ceo" for m in RATING_MANAGERS)


def test_instruction_carries_role_and_narrowed_veto_policy():
    t = instruction_for("business")
    assert "Business Director" in t and "Monetization" in t
    assert "never vetoes an idea by itself" in t  # owner ruling Dec 4
    assert "microphone" in t


def test_parse_good_report():
    r = parse_report("cto", GOOD)
    assert r.ratings["monetization"] == 8.0
    assert r.veto_reasons == ()


def test_parse_rejects_non_json_and_bad_ratings():
    for bad in ["not json", '{"ratings": {}}', '{"ratings": {"monetization": 11}}',
                '{"ratings": {"monetization": 8, "bogus": 1}}']:
        with pytest.raises(ProviderError):
            parse_report("cto", bad)


def test_parse_strips_code_fences_and_ignores_unknown_vetoes():
    text = '```json\n' + json.dumps({"ratings": RATINGS, "veto_reasons": ["illegal", "made_up"]}) + '\n```'
    r = parse_report("qa_security", text)
    assert r.veto_reasons == ("illegal",)


def test_unverifiable_evidence_stays_assumption():
    e = json.dumps({"ratings": RATINGS, "evidence": [
        {"criterion": "monetization", "kind": "verified", "url": "", "excerpt": "", "retrieved_on": None}]})
    result, _ = run_live_scoring(fake_router(payload=e), "a water reminder app")
    assert result.evidence_confidence == 0  # no URL/excerpt/date -> assumption


def test_live_scoring_is_deterministic_and_band_comes_from_code():
    result, reports = run_live_scoring(fake_router(payload=GOOD), "a water reminder app")
    assert len(reports) == 7
    # 8/10 on every criterion -> 80 of 100, band "strong"
    assert result.overall == 80 and result.band == "strong"


def test_one_manager_failing_fails_honestly():
    payload = {m.key: GOOD for m in RATING_MANAGERS}
    payload["cto"] = "garbage"
    with pytest.raises(Exception) as x:
        run_live_scoring(fake_router(payload_by_manager=payload), "an idea")
    assert "cto" in str(x.value)
