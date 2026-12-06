"""Batch 6: what a rating means. One short anchor per criterion for a low
(3), middle (5) and high (8) rating, shown to every rating manager so the same
number means the same thing across managers and across days. Wording is ours.
The score engine and its weights are untouched; this only guides the prompts.
Also a drift check: compare saved scores with a fresh re-score of the same idea."""
from __future__ import annotations

from .scoring import CRITERIA

RUBRIC: dict[str, dict[int, str]] = {
    "problem_importance": {3: "a mild annoyance most people ignore", 5: "a real but occasional problem with easy workarounds",
                           8: "a frequent, costly problem people already try to solve"},
    "audience_potential": {3: "a few hundred possible users, hard to reach", 5: "a clear group of tens of thousands, reachable with effort",
                           8: "millions of possible users and an obvious way to reach them"},
    "differentiation": {3: "many free apps already do the same thing equally well", 5: "similar apps exist but this has one clear edge",
                        8: "no free app does this well, or this does something clearly better"},
    "monetization": {3: "no believable way to earn from it", 5: "one plausible way to earn, small amounts",
                     8: "several believable ways to earn that users already pay for elsewhere"},
    "development_simplicity": {3: "needs servers, accounts, sensors or heavy logic", 5: "a handful of screens with some tricky parts",
                               8: "a few simple screens with local storage only"},
    "free_feasibility": {3: "needs a paid service or paid data to work", 5: "works free but depends on a free tier that can change",
                         8: "runs fully free, offline, with no outside service"},
    "viral_potential": {3: "people use it alone and never mention it", 5: "people might share a result now and then",
                        8: "built to be shared, compared or used with friends"},
    "scalability": {3: "breaks or costs more as users grow", 5: "fine for thousands of users, unclear beyond",
                    8: "cost and effort stay flat as users grow"},
}
assert set(RUBRIC) == {k for k, _ in CRITERIA}

SCALE_NOTE = ("Scale: 0 to 2 is broken or absent, 3 is weak, 5 is average for apps in this space, 8 is clearly strong, "
              "9 to 10 is rare. Do not give 8 or more unless you can say why in the anchor's terms.")


def rubric_text() -> str:
    lines = [SCALE_NOTE]
    for key, _w in CRITERIA:
        a = RUBRIC[key]
        lines.append(f"- {key}: 3 = {a[3]}; 5 = {a[5]}; 8 = {a[8]}.")
    return "\n".join(lines)


def definitions() -> dict:
    return {"scale": SCALE_NOTE, "criteria": [{"key": k, "weight": w, "anchors": {str(n): t for n, t in RUBRIC[k].items()}}
                                              for k, w in CRITERIA]}


def drift_report(pairs: list[dict], tolerance: int = 10) -> dict:
    """pairs: [{"name", "old": int, "new": int}]. Flags ideas whose overall score moved by
    `tolerance` points or more, and reports the mean shift (a one-sided shift is drift)."""
    rows = []
    for p in pairs:
        diff = int(p["new"]) - int(p["old"])
        rows.append({"name": p.get("name", ""), "old": int(p["old"]), "new": int(p["new"]), "diff": diff,
                     "flag": abs(diff) >= tolerance})
    mean_shift = round(sum(r["diff"] for r in rows) / len(rows), 1) if rows else 0.0
    return {"rows": rows, "mean_shift": mean_shift, "flagged": [r["name"] for r in rows if r["flag"]],
            "one_sided": bool(rows) and (all(r["diff"] > 0 for r in rows) or all(r["diff"] < 0 for r in rows)) and abs(mean_shift) >= tolerance / 2}
