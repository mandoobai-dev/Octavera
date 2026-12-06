from types import SimpleNamespace as NS

from octavera.discovery import split_duplicates
from octavera.livestore import LiveStore
from octavera.pipeline import build_evidence


def idea(name, desc, feats, problem="p"):
    return {"name": name, "description": desc, "problem": problem, "features": feats}


def f(url, excerpt, at="2026-12-06T10:00:00+00:00"):
    return NS(url=url, excerpt=excerpt, retrieved_at=at, source_domain="x.org", criterion="market")


def test_evidence_needs_link_and_quote_and_has_date():
    ev = build_evidence([f("https://a.org/1", "  50 apps  here "), f("", "no link"), f("https://a.org/2", ""),
                         f("ftp://x", "bad scheme"), f("https://a.org/1", "50 apps here")])
    assert len(ev) == 1 and ev[0]["quote"] == "50 apps here" and ev[0]["date"] == "2026-12-06"
    assert build_evidence([]) == []


def test_same_name_is_dropped_with_reason_and_idea_kept():
    old = [idea("Water Reminder", "alpha beta", ["log"])]
    kept, dropped = split_duplicates([idea("water  reminder", "totally different words zebra", ["x"])], old)
    assert not kept and dropped[0]["reason"] == "same name" and dropped[0]["idea"]["name"] == "water  reminder"


def test_name_and_features_overlap_dropped_but_different_kept():
    old = [idea("Habit Streak Tracker", "tracks daily habits", ["daily streak counter", "reminder alarm", "weekly chart"])]
    new = [idea("Streak Habit Planner", "plan routines", ["daily streak counter", "reminder alarm", "weekly chart"]),
           idea("Pocket Unit Converter", "convert units offline", ["length", "weight"], problem="units")]
    kept, dropped = split_duplicates(new, old)
    assert [k["name"] for k in kept] == ["Pocket Unit Converter"]
    assert dropped[0]["reason"] == "similar name and features"


def test_rejected_kept_in_store(tmp_path):
    st = LiveStore(tmp_path / "t.db")
    _, dropped = split_duplicates([idea("Water Reminder", "a", ["x"])], [idea("Water Reminder", "b", ["y"])])
    assert st.save_rejected(dropped) == 1
    r = st.list_rejected()
    assert r[0]["name"] == "Water Reminder" and "same name" in r[0]["reason"]
    st.save_results("utility", [{"idea": {"name": "Z", "description": "d"}, "evaluation": {"score": {"overall": 5, "band": "b"}, "status": "approved"}}])
    assert st.known_names_and_ideas()[0]["name"] == "Z"
