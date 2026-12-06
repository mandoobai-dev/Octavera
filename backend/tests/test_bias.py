import json

from octavera.bias import bias_checks, criteria_order, parse_skeptic, skeptic_facts, skeptic_round
from octavera.collaboration import run_evaluation, state_to_dict
from octavera.orchestrator import ManagerReport, instruction_for
from octavera.providers import ProviderResponse, ProviderRouter
from octavera.scoring import CRITERIA

KEYS = [k for k, _ in CRITERIA]


class Fake:
    name, model = "f", "m"

    def __init__(self, skeptic=None, rating=6):
        self.prompts, self.skeptic, self.rating = [], skeptic, rating

    def generate(self, req, timeout_s):
        self.prompts.append((req.manager, req.instruction))
        if req.manager == "skeptic":
            text = self.skeptic if self.skeptic is not None else json.dumps({"fatal_flaws": ["Nobody will open it twice."]})
        elif req.manager == "ceo":
            text = json.dumps({"recommendation": "approve", "rationale": "ok", "risks": []})
        else:
            text = json.dumps({"ratings": {k: self.rating for k in KEYS}, "evidence": [], "veto_reasons": []})
        return ProviderResponse(provider="f", model="m", text=text, input_tokens=1, output_tokens=1)


def rep(m, v):
    return ManagerReport(m, {k: v[i % len(v)] for i, k in enumerate(KEYS)}, (), ())


def test_order_is_repeatable_differs_by_manager_and_keeps_all_weights():
    a, b = criteria_order("cto", "idea"), criteria_order("business", "idea")
    assert a == criteria_order("cto", "idea") and sorted(a) == sorted(KEYS) and a != b
    text = instruction_for("cto", "", a)
    assert all(f"- {k} (weight" in text for k in KEYS)
    assert text.index(f"- {a[0]} (") < text.index(f"- {a[-1]} (")


def test_skeptic_parse_and_unavailable_is_recorded_not_raised():
    assert parse_skeptic('{"fatal_flaws": ["a", "b", "c", "d"]}') == ["a", "b", "c"]
    r = ProviderRouter(providers=[Fake(skeptic="not json")])
    out = skeptic_round(r, "idea")
    assert out["status"] == "unavailable" and out["flaws"] == [] and skeptic_facts(out) == ""


def test_skeptic_flaws_reach_raters_as_opinion_and_state_records_them():
    f = Fake()
    st = run_evaluation(ProviderRouter(providers=[f]), "A generic idea about stretching")
    rater_prompts = [p for m, p in f.prompts if m not in ("skeptic", "ceo")]
    assert rater_prompts and all("Nobody will open it twice." in p and "not verified" in p for p in rater_prompts)
    d = state_to_dict(st)
    assert d["skeptic"]["status"] == "ok" and d["bias_checks"]["manager_means"] and d["score"]["overall"] > 0


def test_skeptic_never_sees_ratings():
    f = Fake()
    run_evaluation(ProviderRouter(providers=[f]), "idea")
    assert f.prompts[0][0] == "skeptic"


def test_bias_flags():
    reports = [rep("a", [5, 6]), rep("b", [5, 6]), rep("c", [9, 10]), rep("d", [3]), rep("e", [5, 6])]
    b = bias_checks(reports)
    flags = {(x["manager"], x["flag"]) for x in b["flags"]}
    assert ("c", "lenient") in flags and ("c", "inflated") in flags and ("d", "flat") in flags and ("d", "harsh") in flags
    assert b["high_spread"]
