"""Milestone 2: structured collaboration between the eight managers.

Shared project state (messages, per-manager status, decision history) plus a
CEO decision step. Plan sec. 3: agents collaborate through structured messages
and shared state. Plan sec. 5: the score is computed by code; the CEO may
reject regardless of score. Rules enforced by CODE, not by the AI:
  - any veto  -> rejected
  - band "postpone" -> rejected
  - the AI can only add reasons or recommend rejection; it can never turn a
    code-level rejection into an approval.
If a manager or the CEO cannot answer, the state says so (failed / pending).
Nothing is invented."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from .managers import MANAGERS
from .orchestrator import RATING_MANAGERS, ManagerReport, _valid_report
from .providers.base import (AllProvidersUnavailable, ProviderError, ProviderRequest,
                             ProviderRouter)
from .scoring import CRITERIA, BANDS, Evidence, ScoreResult, score_idea

DISAGREEMENT_SPREAD = 4.0  # a criterion where two managers differ by >= 4 points
APPROVABLE_BANDS = ("exceptional", "strong", "good")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Message:
    seq: int
    sender: str
    recipient: str
    kind: str  # report | disagreement | decision | error
    body: dict
    at: str = field(default_factory=_now)


@dataclass
class ProjectState:
    idea_text: str
    status: str = "created"  # created -> evaluating -> awaiting_ceo -> approved | rejected | blocked
    manager_status: dict[str, str] = field(default_factory=lambda: {m.key: "idle" for m in MANAGERS})
    manager_errors: dict[str, str] = field(default_factory=dict)
    messages: list[Message] = field(default_factory=list)
    decisions: list[dict] = field(default_factory=list)  # decision history
    score: ScoreResult | None = None
    reports: list[ManagerReport] = field(default_factory=list)
    research: list[dict] = field(default_factory=list)
    skeptic: dict | None = None  # Batch 5: fatal-flaw round before scoring
    bias: dict | None = None  # Batch 5: checks on the judges, report only

    def send(self, sender: str, recipient: str, kind: str, body: dict) -> Message:
        m = Message(len(self.messages) + 1, sender, recipient, kind, body)
        self.messages.append(m)
        return m

    def record_decision(self, manager: str, decision: str, reasons: list[str]) -> None:
        self.decisions.append({"seq": len(self.decisions) + 1, "manager": manager,
                               "decision": decision, "reasons": reasons, "at": _now()})


def _evidence(reports: list[ManagerReport], findings: list) -> list[Evidence]:
    """Verified evidence comes ONLY from code-fetched findings (URL, timestamp,
    excerpt recorded by the connector). Whatever the AI labels 'verified' is
    demoted to an assumption: a model cannot vouch for its own sources."""
    out = [Evidence(f.criterion, "verified", f.source_domain, f.url, f.retrieved_on, f.excerpt) for f in findings]
    for r in reports:
        for e in r.evidence:
            out.append(Evidence(e.criterion, "assumption", e.source_domain, e.url, e.retrieved_on, e.excerpt))
    return out


def find_disagreements(reports: list[ManagerReport]) -> list[dict]:
    out = []
    for key, _w in CRITERIA:
        vals = [(r.manager, r.ratings[key]) for r in reports]
        lo, hi = min(vals, key=lambda x: x[1]), max(vals, key=lambda x: x[1])
        if hi[1] - lo[1] >= DISAGREEMENT_SPREAD:
            out.append({"criterion": key, "low": {"manager": lo[0], "rating": lo[1]},
                        "high": {"manager": hi[0], "rating": hi[1]}})
    return out


_CEO_INSTRUCTION = """You are the CEO / Executive Director of an app factory. You do not rate.
The seven managers rated an idea; code computed the score. Facts (from code):
{facts}

Decide whether to approve the idea for development. Rules:
- Answer with JSON only: {{"recommendation": "approve"|"reject", "rationale": "<2-3 sentences>", "risks": ["<short>", ...]}}
- You cannot change the score. A veto or a postpone band is already a rejection by code.
- Resolve the listed disagreements briefly in the rationale. Do not invent facts or statistics."""


def parse_ceo(text: str) -> dict:
    try:
        d = json.loads(text.strip().removeprefix("```json").removeprefix("```").removesuffix("```"))
    except ValueError:
        raise ProviderError("ceo: answer was not JSON") from None
    if not isinstance(d, dict) or d.get("recommendation") not in ("approve", "reject"):
        raise ProviderError("ceo: recommendation must be approve or reject")
    rationale = d.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ProviderError("ceo: missing rationale")
    risks = [str(x)[:200] for x in (d.get("risks") or []) if isinstance(x, str)][:6]
    return {"recommendation": d["recommendation"], "rationale": rationale.strip()[:800], "risks": risks}


def ceo_decide(router: ProviderRouter, state: ProjectState) -> None:
    """CEO step. Code-level rejections come first; the AI only narrates and can
    add a rejection. If the AI fails twice, the decision stays pending."""
    s = state.score
    assert s is not None
    code_reasons: list[str] = []
    if s.vetoed:
        code_reasons += [f"veto:{v}" for v in s.veto_reasons]
    if s.band == "postpone":
        code_reasons.append("band:postpone")
    facts = json.dumps({"overall": s.overall, "band": s.band, "evidence_confidence": s.evidence_confidence,
                        "strengths": s.strengths, "weaknesses": s.weaknesses, "veto_reasons": s.veto_reasons,
                        "disagreements": find_disagreements(state.reports)}, indent=1)
    state.manager_status["ceo"] = "running"
    advice = None
    err = None
    instruction = _CEO_INSTRUCTION.format(facts=facts)
    for attempt in range(2):
        try:
            resp = router.generate(ProviderRequest(manager="ceo", idea_text=state.idea_text,
                                                   instruction=instruction, max_output_tokens=600))
            advice = parse_ceo(resp.text)
            break
        except (ProviderError, AllProvidersUnavailable) as e:
            err = str(e)
            instruction += f"\nYour previous answer was invalid ({err[:300]}). JSON only, exactly the schema above."
    if code_reasons:
        decision = "rejected"
        reasons = code_reasons + ([advice["rationale"]] if advice else [])
    elif advice is None:
        state.manager_status["ceo"] = "failed"
        state.manager_errors["ceo"] = err or "no answer"
        state.status = "blocked"
        state.send("ceo", "all", "error", {"error": state.manager_errors["ceo"]})
        state.record_decision("ceo", "pending", ["CEO unavailable; no decision was made"])
        return
    elif advice["recommendation"] == "reject":
        decision, reasons = "rejected", [advice["rationale"]]
    else:
        decision, reasons = "approved", [advice["rationale"]]
    state.manager_status["ceo"] = "done"
    state.send("ceo", "all", "decision", {"decision": decision, "reasons": reasons,
                                          "risks": advice["risks"] if advice else [],
                                          "decided_by": "code+ai" if advice else "code"})
    state.record_decision("ceo", decision, reasons)
    state.status = decision


def run_evaluation(router: ProviderRouter, idea_text: str,
                   ceo_router: ProviderRouter | None = None,
                   findings: list | None = None,
                   on_step: Callable[[ProjectState], None] | None = None) -> ProjectState:
    """Idea in, structured collaboration, CEO decision out."""
    findings = findings or []
    facts = "\n".join(f"- [{f.connector}] {f.excerpt}" for f in findings)
    st = ProjectState(idea_text=idea_text, status="evaluating")
    st.research = [f.__dict__ for f in findings]
    from .bias import bias_checks, skeptic_facts, skeptic_round
    st.skeptic = skeptic_round(router, idea_text)  # blind: it sees no rating
    sk = skeptic_facts(st.skeptic)
    if sk:
        facts = (facts + "\n\n" if facts else "") + sk
    for m in RATING_MANAGERS:
        st.manager_status[m.key] = "running"
        try:
            rep = _valid_report(router, m.key, idea_text, facts)
        except (AllProvidersUnavailable, ProviderError) as e:
            st.manager_status[m.key] = "failed"
            st.manager_errors[m.key] = str(e)
            st.send(m.key, "ceo", "error", {"error": str(e)})
            st.record_decision(m.key, "failed", [str(e)])
        else:
            st.manager_status[m.key] = "done"
            st.reports.append(rep)
            st.send(m.key, "ceo", "report", {"ratings": dict(rep.ratings), "veto_reasons": list(rep.veto_reasons)})
            st.record_decision(m.key, "veto" if rep.veto_reasons else "rated",
                               list(rep.veto_reasons))
        if on_step:
            on_step(st)
    if st.manager_errors:
        st.status = "blocked"  # no score from partial data
        return st
    st.bias = bias_checks(st.reports)
    dis = find_disagreements(st.reports)
    if dis:
        st.send("ceo", "all", "disagreement", {"items": dis})
    st.score = score_idea({r.manager: r.ratings for r in st.reports},
                          _evidence(st.reports, findings),
                          [v for r in st.reports for v in r.veto_reasons])
    st.status = "awaiting_ceo"
    ceo_decide(ceo_router or router, st)
    return st


def state_to_dict(st: ProjectState) -> dict:
    s = st.score
    return {
        "idea_text": st.idea_text, "status": st.status, "research": st.research,
        "manager_status": st.manager_status, "manager_errors": st.manager_errors,
        "skeptic": st.skeptic, "bias_checks": st.bias,
        "messages": [m.__dict__ for m in st.messages], "decisions": st.decisions,
        "score": None if s is None else {
            "overall": s.overall, "band": s.band, "band_label": BANDS[s.band],
            "points": s.points, "evidence_confidence": s.evidence_confidence,
            "veto_reasons": list(s.veto_reasons), "strengths": list(s.strengths),
            "weaknesses": list(s.weaknesses)},
    }
