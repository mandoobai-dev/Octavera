"""Discovery pipeline: ideas -> research -> 8-manager evaluation -> store."""
from __future__ import annotations

from .collaboration import run_evaluation, state_to_dict
from .discovery import IdeaStore, generate_ideas
from .providers.base import ProviderRouter
from .research import ResearchRunner


def idea_text(idea: dict) -> str:
    return (f"{idea['name']}: {idea['description']} Problem: {idea['problem']} "
            f"Audience: {idea['audience']} Features: {', '.join(idea['features'])}")[:1900]


def build_evidence(findings) -> list[dict]:
    """One evidence row per finding: link, quote and date. A finding with no
    link or no quote is not evidence and is left out. Filled by code only."""
    out, seen = [], set()
    for f in findings:
        url, quote = (f.url or "").strip(), " ".join((f.excerpt or "").split())
        if not url.startswith(("http://", "https://")) or not quote or (url, quote) in seen:
            continue
        seen.add((url, quote))
        out.append({"url": url, "quote": quote[:400], "date": (f.retrieved_at or "")[:10],
                    "source": f.source_domain, "criterion": f.criterion})
    return out


def discover_and_evaluate(router: ProviderRouter, ceo_router: ProviderRouter | None, runner: ResearchRunner,
                          store: IdeaStore, category: str, count: int, topic: str | None = None) -> dict:
    ideas, dropped = generate_ideas(router, category, count, store.ideas(), topic=topic)
    results = []
    for idea in ideas:
        findings, research_errors = runner.run(idea["search_terms"])
        st = run_evaluation(router, idea_text(idea), ceo_router, findings=findings)
        rec = {"idea": idea, "evaluation": state_to_dict(st), "research_errors": research_errors}
        # Plan sec. 4: market evidence and sources are filled by code.
        rec["idea"]["market_evidence"] = [f.excerpt for f in findings]
        rec["idea"]["sources"] = [{"url": f.url, "retrieved_at": f.retrieved_at} for f in findings]
        # Batch 3: link + quote + date per piece of evidence; no evidence is stated, not hidden.
        rec["idea"]["evidence"] = build_evidence(findings)
        rec["idea"]["evidence_status"] = "linked" if rec["idea"]["evidence"] else "no_evidence"
        store.add(rec)
        results.append(rec)
    out = {"category": category, "results": results,
           "duplicates_dropped": [{k: v for k, v in d.items() if k != "idea"} for d in dropped],
           "rejected_records": dropped}
    if topic is not None:
        out["topic"] = topic
    return out
