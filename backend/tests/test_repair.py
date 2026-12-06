"""Batch 2: repair loop stop rules and exact-error retries. Fakes only."""
import json

from octavera.orchestrator import _retry_nudge, _valid_report
from octavera.providers.base import OutboundGuard, ProviderRequest, ProviderResponse, ProviderRouter
from octavera.repair import run_repair_loop


def make(seq):
    """analyze() answers from seq (list of error dicts); repair changes files unless told not to."""
    state = {"i": 0, "repairs": 0, "writes": 0}

    def analyze():
        errs = seq[min(state["i"], len(seq) - 1)]
        state["i"] += 1
        return errs, {}, "raw"

    def repair(out, flaws):
        state["repairs"] += 1
        return state.get("changed", ["lib/screens/a_screen.dart"])

    def write():
        state["writes"] += 1
    return state, analyze, repair, write


def test_clean_after_one_repair():
    st, a, r, w = make([{"lib/a.dart": ["line 1: x"]}, {}])
    rounds = run_repair_loop(a, r, w)
    assert [x["stop"] for x in rounds] == [None, "clean"] and st["repairs"] == 1 and st["writes"] == 1


def test_same_error_twice_stops_as_repeated():
    st, a, r, w = make([{"lib/a.dart": ["line 1: x"]}])  # never changes
    rounds = run_repair_loop(a, r, w, max_rounds=5)
    assert rounds[-1]["stop"] == "repeated" and st["repairs"] == 1  # one repair, then the same error: stop


def test_cap_stops_when_errors_keep_changing():
    st, a, r, w = make([{"f": ["e1"]}, {"f": ["e2"]}, {"f": ["e3"]}])
    rounds = run_repair_loop(a, r, w, max_rounds=3)
    assert len(rounds) == 3 and rounds[-1]["stop"] == "cap" and st["repairs"] == 2


def test_nothing_changed_stops():
    st, a, r, w = make([{"f": ["e1"]}, {"f": ["e2"]}])
    st["changed"] = []
    rounds = run_repair_loop(a, r, w)
    assert rounds[-1]["stop"] == "nothing_changed" and st["writes"] == 0


def test_rater_retry_carries_the_exact_error():
    seen = []

    class Fake:
        name = "fake"
        def generate(self, req: ProviderRequest, t):
            seen.append(req.instruction)
            return ProviderResponse("fake", "m", "not json" if len(seen) == 1 else json.dumps(
                {"ratings": {k: 7 for k in ["problem_importance", "audience_potential", "differentiation", "monetization",
                                            "development_simplicity", "free_feasibility", "viral_potential", "scalability"]},
                 "evidence": [], "veto_reasons": []}))

    r = ProviderRouter(providers=[Fake()], guard=OutboundGuard(), retries=0)
    rep = _valid_report(r, "business", "an idea")
    assert rep.ratings["scalability"] == 7
    assert "answer was not JSON" in seen[1] and "answer was not JSON" not in seen[0]
    assert "boom" in _retry_nudge("boom")


def test_repair_files_reasks_with_validator_message(monkeypatch):
    from octavera import generator
    plan = {"name": "Habit", "category": "app", "architecture": {"dependencies": ["shared_preferences"], "data_models": []}}
    calls = []

    class Fake:
        name = "fake"
        def generate(self, req, t):
            calls.append(req.instruction)
            return ProviderResponse("fake", "m", "bad" if len(calls) == 1 else "good")

    def fake_validate(src, cls, pkg, deps, bilingual=False):
        if src != "good":
            raise generator.GenerationError("class missing")
        return "fixed\n"

    monkeypatch.setattr(generator, "validate_screen", fake_validate)
    monkeypatch.setattr(generator, "refresh_l10n", lambda *a, **k: None)
    files = {"lib/screens/home_screen.dart": "old"}
    out = "  error \u2022 bad thing \u2022 lib/screens/home_screen.dart:3:1 \u2022 x"
    r = ProviderRouter(providers=[Fake()], guard=OutboundGuard(), retries=0)
    changed = generator.repair_files(r, plan, files, out)
    assert changed == ["lib/screens/home_screen.dart"] and files["lib/screens/home_screen.dart"] == "fixed\n"
    assert "class missing" in calls[1] and "class missing" not in calls[0]


def test_build_records_survive_a_wiped_local_file(tmp_path):
    from octavera.github_builds import GitHubBuilds
    from octavera.livestore import LiveStore
    mirror = LiveStore(str(tmp_path / "live.db"))
    store = tmp_path / "builds.json"
    g = GitHubBuilds(token="t", store=store, mirror=mirror)
    g._put({"id": "b1", "stage": "done", "started": 1})
    g._put({"id": "b2", "stage": "failed", "started": 2})
    store.unlink()  # what a Render redeploy does
    g2 = GitHubBuilds(token="t", store=store, mirror=mirror)
    assert sorted(b["id"] for b in g2._load()) == ["b1", "b2"] and store.is_file()
    assert g2._get("b2")["stage"] == "failed"


def test_broken_mirror_never_breaks_builds(tmp_path):
    from octavera.github_builds import GitHubBuilds

    class Broken:
        def save_build(self, rec): raise RuntimeError("d1 down")
        def list_builds(self): raise RuntimeError("d1 down")

    g = GitHubBuilds(token="t", store=tmp_path / "b.json", mirror=Broken())
    g._put({"id": "x", "stage": "queued"})
    assert g._load()[0]["id"] == "x"
    (tmp_path / "b.json").unlink()
    assert g._load() == []


SAMPLE_TEST_OUT = """
00:03 +0: loading test/widget_test.dart
══╡ EXCEPTION CAUGHT BY WIDGETS LIBRARY ╞═══════════════════════════════════════════════════════════
The following _TypeError was thrown building HomeScreen(dirty, state: _HomeScreenState#1):
type 'Null' is not a subtype of type 'String' in type cast

The relevant error-causing widget was:
  HomeScreen
When the exception was thrown, this was the stack:
#0      _HomeScreenState.build (package:micro_routine/screens/home_screen.dart:88:21)
#1      StatefulElement.build (package:flutter/src/widgets/framework.dart:5000:27)
════════════════════════════════════════════════════════════════════════════════════════════════════
00:04 +0 -1: Some tests failed.
"""


def test_parse_test_failures_maps_stack_to_screen_file():
    from octavera.repair import parse_test_failures
    got = parse_test_failures(SAMPLE_TEST_OUT)
    assert list(got) == ["lib/screens/home_screen.dart"]
    assert "line 88" in got["lib/screens/home_screen.dart"][0] and "_TypeError" in got["lib/screens/home_screen.dart"][0]
    assert parse_test_failures("00:01 +3: All tests passed!") == {}
    assert parse_test_failures("") == {}
