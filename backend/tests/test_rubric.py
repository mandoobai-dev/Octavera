from octavera.orchestrator import instruction_for
from octavera.rubric import RUBRIC, definitions, drift_report, rubric_text
from octavera.scoring import CRITERIA


def test_every_criterion_has_three_anchors_and_reaches_the_prompt():
    for k, _ in CRITERIA:
        assert set(RUBRIC[k]) == {3, 5, 8} and all(RUBRIC[k].values())
    text = instruction_for("cto")
    assert "What the numbers mean" in text and all(f"- {k}: 3 =" in text for k, _ in CRITERIA)
    assert rubric_text() in text


def test_definitions_shape():
    d = definitions()
    assert [c["key"] for c in d["criteria"]] == [k for k, _ in CRITERIA] and d["criteria"][0]["anchors"]["8"]


def test_drift_report():
    r = drift_report([{"name": "a", "old": 70, "new": 52}, {"name": "b", "old": 60, "new": 58}])
    assert r["flagged"] == ["a"] and r["one_sided"] is True and r["mean_shift"] == -10.0
    assert drift_report([])["rows"] == []
    assert drift_report([{"name": "a", "old": 50, "new": 52}, {"name": "b", "old": 50, "new": 47}])["one_sided"] is False
