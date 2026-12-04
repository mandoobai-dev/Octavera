"""M2 collaboration with fake providers: no network, ever."""
import json

from octavera.collaboration import find_disagreements, parse_ceo, run_evaluation, state_to_dict
from octavera.orchestrator import RATING_MANAGERS
from octavera.providers.base import OutboundGuard, ProviderError, ProviderRequest, ProviderResponse, ProviderRouter
import pytest

CRIT = ["problem_importance", "audience_potential", "differentiation", "monetization",
        "development_simplicity", "free_feasibility", "viral_potential", "scalability"]


def rating(v, veto=()):
    return json.dumps({"ratings": {k: v for k in CRIT}, "evidence": [], "veto_reasons": list(veto)})


def router(per_manager=None, ceo=None, default=8):
    class Fake:
        name = "fake"
        def generate(self, req: ProviderRequest, t):
            if req.manager == "ceo":
                if ceo is None:
                    raise ProviderError("down")
                return ProviderResponse("fake", "m", ceo)
            return ProviderResponse("fake", "m", (per_manager or {}).get(req.manager, rating(default)))
    return ProviderRouter(providers=[Fake()], guard=OutboundGuard(), retries=0)


APPROVE = json.dumps({"recommendation": "approve", "rationale": "Solid.", "risks": ["crowded"]})
REJECT = json.dumps({"recommendation": "reject", "rationale": "Weak.", "risks": []})
IDEA = "A simple habit tracker with reminders."


def test_approved_flow_records_messages_and_history():
    st = run_evaluation(router(ceo=APPROVE), IDEA)
    assert st.status == "approved"
    assert [m.kind for m in st.messages].count("report") == 7
    assert st.messages[-1].kind == "decision" and st.messages[-1].sender == "ceo"
    assert st.manager_status["ceo"] == "done" and all(v == "done" for v in st.manager_status.values())
    assert [d["manager"] for d in st.decisions][-1] == "ceo"


def test_veto_forces_rejection_even_if_ceo_approves():
    st = run_evaluation(router({"qa_security": rating(9, ["serious_security_flaw"])}, ceo=APPROVE), IDEA)
    assert st.status == "rejected" and st.score.band == "vetoed"
    assert "veto:serious_security_flaw" in st.decisions[-1]["reasons"]


def test_low_band_rejected_by_code():
    st = run_evaluation(router(ceo=APPROVE, default=2), IDEA)
    assert st.status == "rejected" and "band:postpone" in st.decisions[-1]["reasons"]


def test_ceo_can_reject_a_good_score():
    st = run_evaluation(router(ceo=REJECT), IDEA)
    assert st.score.overall >= 50 and st.status == "rejected"


def test_ceo_down_is_pending_not_invented():
    st = run_evaluation(router(ceo=None), IDEA)
    assert st.status == "blocked" and st.decisions[-1]["decision"] == "pending"
    assert st.manager_status["ceo"] == "failed"


def test_manager_failure_blocks_without_partial_score():
    st = run_evaluation(router({"cto": "not json"}, ceo=APPROVE), IDEA)
    assert st.status == "blocked" and st.score is None
    assert st.manager_status["cto"] == "failed" and "cto" in st.manager_errors


def test_disagreement_detected_and_messaged():
    lo = json.dumps({"ratings": {k: 2 for k in CRIT}})
    st = run_evaluation(router({"business": lo}, ceo=APPROVE), IDEA)
    assert any(m.kind == "disagreement" for m in st.messages)
    assert find_disagreements(st.reports)[0]["low"]["manager"] == "business"


def test_parse_ceo_rejects_bad_answers():
    for bad in ("x", "{}", json.dumps({"recommendation": "maybe", "rationale": "a"}),
                json.dumps({"recommendation": "approve"})):
        with pytest.raises(ProviderError):
            parse_ceo(bad)


def test_state_serializes():
    d = state_to_dict(run_evaluation(router(ceo=APPROVE), IDEA))
    json.dumps(d)
    assert d["status"] == "approved" and d["score"]["overall"] > 0
