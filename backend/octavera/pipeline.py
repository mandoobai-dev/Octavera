"""Discovery pipeline: ideas -> research -> 8-manager evaluation -> store."""
from __future__ import annotations

from .collaboration import run_evaluation, state_to_dict
from .discovery import IdeaStore, generate_ideas
from .providers.base import ProviderRouter
from .research import ResearchRunner


def idea_text(idea: dict) -> str:
    return (f"{idea['name']}: {idea['description']} Problem: {idea['problem']} "
            f"Audience: {idea['audience']} Features: {', '.join(idea['features'])}")[:1900]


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
        store.add(rec)
        results.append(rec)
    out = {"category": category, "results": results, "duplicates_dropped": dropped}
    if topic is not None:
        out["topic"] = topic
    return out
