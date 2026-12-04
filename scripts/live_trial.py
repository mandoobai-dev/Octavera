"""Real end-to-end run: 7 rating managers + CEO decision through the real
provider chain. Writes the full structured result (ratings, messages, CEO
decision, which provider answered each call) to live_result.json. Never prints
keys. Idea text is generic by design (outbound guard also enforces it)."""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from octavera.collaboration import run_evaluation, state_to_dict  # noqa: E402
from octavera.providers import build_ceo_router_from_env, build_router_from_env  # noqa: E402

IDEA = os.environ.get("IDEA_TEXT") or "simple offline habit tracker with reminders"


def main() -> int:
    env = dict(os.environ)
    env.setdefault("GEMINI_MODEL", "gemini-3.5-flash-lite")
    env.setdefault("GEMINI_CEO_MODEL", "gemini-3.1-pro-preview")
    router = build_router_from_env(env)
    ceo = build_ceo_router_from_env(env)
    if router is None:
        print("no providers configured")
        return 1
    print("rater chain:", [p.name for p in router.providers])
    print("ceo chain:", [f"{p.name}:{getattr(p, 'model', '?')}" for p in ceo.providers])
    st = run_evaluation(router, IDEA, ceo)
    out = state_to_dict(st)
    out["usage"] = router.usage_log + ceo.usage_log
    with open("live_result.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("status:", st.status)
    print("managers:", st.manager_status)
    for e in st.manager_errors.items():
        print("error:", e[0], e[1][:200])
    if st.score:
        print("score:", st.score.overall, st.score.band)
    for u in out["usage"]:
        print("call:", u)
    return 0 if st.status in ("approved", "rejected") else 2


if __name__ == "__main__":
    sys.exit(main())
