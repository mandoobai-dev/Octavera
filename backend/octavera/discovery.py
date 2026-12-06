"""Milestone 3: idea discovery (plan sec. 4). The Chief Innovation Officer
proposes a batch; code validates every field, drops duplicates, researches each
idea through the public connectors, and sends it to the 8-manager evaluation.
Market evidence and sources are filled by CODE from connector findings, never
by the AI.

Duplicate check is LEXICAL (TF-IDF cosine on name, description and problem
text), not true semantic similarity: no free embedding model is wired in yet.
It catches reworded copies that share vocabulary, and it is documented as such.
"""
from __future__ import annotations

import json
import math
import re
import uuid
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .providers.base import AllProvidersUnavailable, ProviderError, ProviderRequest, ProviderRouter
from .research import ConnectorError, clean_query

SIMILARITY_THRESHOLD = 0.55
CATEGORIES = ("productivity", "utility", "calculator_converter", "education", "offline",
              "simple_game", "personal_organization", "small_business", "ai_powered")
_STOP = set("a an the and or of to for in on with your you is are it this that app application "
            "simple easy use using based mobile phone android users user".split())

_INSTRUCTION = """You are the Chief Innovation Officer of an app factory. Propose {count} ORIGINAL,
useful Android app ideas in the category "{category}" that a solo developer can build with Flutter,
fully free, working offline where possible. Do not copy protected products.
Do not repeat the ideas listed under "avoid" in the input.

Answer with JSON only, no other text:
{{"ideas": [{{
  "name": "<short name>", "description": "<2 sentences>", "problem": "<problem solved>",
  "audience": "<target audience>", "features": ["<feature>", ...3-6],
  "category": "{category}", "competitors": ["<known similar apps, if you are sure>"],
  "differentiation": "<how it differs>", "monetization": ["<free option>", ...],
  "complexity": "low"|"medium"|"high", "effort": "<estimate, e.g. 2-3 weeks solo>",
  "free_feasibility": "<why it can be built and run for free>", "risks": ["<risk>", ...],
  "search_terms": "<2-3 generic English words describing the topic, letters only>"}}]}}
Rules: no personal data, no URLs, no invented statistics. Competitors and claims are your own
knowledge (assumptions), not verified facts.
Language: write description, problem, audience, features, differentiation, free_feasibility, effort,
monetization and risks in simple Modern Standard Arabic. Keep the app "name" and the names in
"competitors" in their original language, and keep "search_terms" in English letters only."""

_INSTRUCTION_TOPIC = """You are the Chief Innovation Officer of an app factory. Propose {count} ORIGINAL,
useful Android app ideas about the topic "{topic}" that a solo developer can build with Flutter,
fully free, working offline where possible. Do not copy protected products.
Do not repeat the ideas listed under "avoid" in the input.

Answer with JSON only, no other text:
{{"ideas": [{{
  "name": "<short name>", "description": "<2 sentences>", "problem": "<problem solved>",
  "audience": "<target audience>", "features": ["<feature>", ...3-6],
  "category": "<closest of: {categories}>", "competitors": ["<known similar apps, if you are sure>"],
  "differentiation": "<how it differs>", "monetization": ["<free option>", ...],
  "complexity": "low"|"medium"|"high", "effort": "<estimate, e.g. 2-3 weeks solo>",
  "free_feasibility": "<why it can be built and run for free>", "risks": ["<risk>", ...],
  "search_terms": "<2-3 generic English words describing the topic, letters only>"}}]}}
Rules: no personal data, no URLs, no invented statistics. Competitors and claims are your own
knowledge (assumptions), not verified facts.
Language: write description, problem, audience, features, differentiation, free_feasibility, effort,
monetization and risks in simple Modern Standard Arabic. Keep the app "name" and the names in
"competitors" in their original language, and keep "search_terms" in English letters only."""

REQUIRED_STR = ("name", "description", "problem", "audience", "category", "differentiation",
                "complexity", "effort", "free_feasibility", "search_terms")
REQUIRED_LIST = ("features", "competitors", "monetization", "risks")


class IdeaError(ValueError):
    pass


def parse_ideas(text: str, category: str, model_category: bool = False) -> list[dict]:
    try:
        d = json.loads(text.strip().removeprefix("```json").removeprefix("```").removesuffix("```"))
    except ValueError:
        raise ProviderError("innovation: answer was not JSON") from None
    items = d.get("ideas") if isinstance(d, dict) else None
    if not isinstance(items, list) or not items:
        raise ProviderError("innovation: no ideas list")
    out = []
    for raw in items:
        try:
            out.append(validate_idea(raw, category, model_category=model_category))
        except IdeaError:
            continue  # an invalid idea is dropped, never repaired by guessing
    if not out:
        raise ProviderError("innovation: no valid ideas")
    return out


def validate_idea(raw, category: str, model_category: bool = False) -> dict:
    if not isinstance(raw, dict):
        raise IdeaError("not an object")
    idea: dict = {}
    for k in REQUIRED_STR:
        v = raw.get(k)
        if not isinstance(v, str) or not v.strip():
            raise IdeaError(f"missing {k}")
        idea[k] = " ".join(v.split())[:600]
    for k in REQUIRED_LIST:
        v = raw.get(k)
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            raise IdeaError(f"bad {k}")
        idea[k] = [" ".join(x.split())[:200] for x in v][:8]
    if not idea["features"]:
        raise IdeaError("no features")
    if idea["complexity"] not in ("low", "medium", "high"):
        raise IdeaError("bad complexity")
    if model_category and raw.get("category") in CATEGORIES:
        idea["category"] = raw["category"]
    else:
        idea["category"] = category
    try:
        idea["search_terms"] = clean_query(re.sub(r"[^A-Za-z0-9 ]", " ", idea["search_terms"]))
    except Exception:
        raise IdeaError("bad search_terms") from None
    idea["id"] = "idea-" + uuid.uuid4().hex[:10]
    return idea


# ------------------------------ similarity ---------------------------------

def _tokens(idea: dict) -> list[str]:
    text = f"{idea['name']} {idea['name']} {idea['description']} {idea['problem']}".lower()
    return [w for w in re.findall(r"[a-z0-9]+", text) if w not in _STOP and len(w) > 2]


def similarity_matrix(a: dict, others: list[dict]) -> list[float]:
    docs = [Counter(_tokens(x)) for x in [a, *others]]
    n = len(docs)
    df = Counter(w for d in docs for w in d)
    idf = {w: math.log((1 + n) / (1 + c)) + 1 for w, c in df.items()}

    def vec(d):
        return {w: c * idf[w] for w, c in d.items()}

    def cos(x, y):
        dot = sum(v * y.get(w, 0) for w, v in x.items())
        nx = math.sqrt(sum(v * v for v in x.values()))
        ny = math.sqrt(sum(v * v for v in y.values()))
        return dot / (nx * ny) if nx and ny else 0.0

    va = vec(docs[0])
    return [cos(va, vec(d)) for d in docs[1:]]


def _norm_name(name: str) -> list[str]:
    return sorted(w for w in re.findall(r"[a-z0-9]+", name.lower()) if w not in _STOP and len(w) > 2)


def _jaccard(a, b) -> float:
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a and b else 0.0


def _feature_tokens(idea: dict) -> list[str]:
    return [w for f in idea.get("features", []) for w in re.findall(r"[a-z0-9]+", f.lower())
            if w not in _STOP and len(w) > 2]


def duplicate_score(idea: dict, other: dict, cosine: float) -> tuple[float, str]:
    """Strongest of three lexical signals: TF-IDF cosine on the text, the same
    name once stop words are removed (or a near-identical one), and a shared
    name plus shared feature words. Still lexical, not semantic."""
    na, nb = _norm_name(idea["name"]), _norm_name(other["name"])
    nj = _jaccard(na, nb)
    if na and na == nb:
        return 1.0, "same name"
    if nj >= 0.8:
        return round(max(cosine, nj), 2), "near-identical name"
    fj = _jaccard(_feature_tokens(idea), _feature_tokens(other))
    if nj >= 0.3 and fj >= 0.6:
        return round(max(cosine, (nj + fj) / 2 + 0.2), 2), "similar name and features"
    return cosine, "similar text"


def split_duplicates(new: list[dict], existing: list[dict], threshold: float = SIMILARITY_THRESHOLD):
    """Returns (kept, dropped). Each dropped record keeps the reason, the idea it
    matched and the idea itself, so a rejected idea is never lost silently."""
    kept: list[dict] = []
    dropped: list[dict] = []
    pool = list(existing)
    for idea in new:
        if pool:
            sims = similarity_matrix(idea, pool)
            scored = [duplicate_score(idea, pool[i], sims[i]) for i in range(len(pool))]
            j = max(range(len(scored)), key=lambda i: scored[i][0])
            if scored[j][0] >= threshold:
                dropped.append({"name": idea["name"], "similar_to": pool[j]["name"],
                                "similarity": round(scored[j][0], 2), "reason": scored[j][1], "idea": idea})
                continue
        kept.append(idea)
        pool.append(idea)
    return kept, dropped


# ------------------------------ generation ---------------------------------

def generate_ideas(router: ProviderRouter, category: str, count: int, existing: list[dict],
                   topic: str | None = None) -> tuple[list[dict], list[dict]]:
    """Category run, or a free-text topic run (user-typed, sanitized, length-capped)."""
    if topic is not None:
        topic = " ".join(topic.split())[:140]
        if not topic:
            raise IdeaError("empty topic")
        label, model_cat = topic, True
        instruction = _INSTRUCTION_TOPIC.format(count=count, topic=topic, categories=", ".join(CATEGORIES))
    else:
        if category not in CATEGORIES:
            raise IdeaError(f"unknown category: {category}")
        label, model_cat = category, False
        instruction = _INSTRUCTION.format(count=count, category=category)
    count = max(1, min(int(count), 5))
    avoid = "; ".join(i["name"] for i in existing[-30:])
    err = None
    for attempt in range(2):
        try:
            resp = router.generate(ProviderRequest(
                manager="innovation", idea_text=f"topic {label}; avoid: {avoid}"[:900],
                instruction=instruction, max_output_tokens=3000))
            stamped = category if topic is None else "custom"
            return split_duplicates(parse_ideas(resp.text, stamped, model_category=model_cat), existing)
        except (ProviderError, AllProvidersUnavailable) as e:
            err = e
            instruction += "\nYour previous answer was invalid. JSON only, exactly the schema above."
    raise err  # type: ignore[misc]


# -------------------------------- store ------------------------------------

@dataclass
class IdeaStore:
    """Simple JSON-file store for Milestone 3 (the Postgres schema in db/ is
    wired in a later milestone). Keeps ideas and their evaluations."""
    path: Path
    items: list[dict] = field(default_factory=list)

    def __post_init__(self):
        self.path = Path(self.path)
        if self.path.exists():
            self.items = json.loads(self.path.read_text())

    def add(self, record: dict) -> None:
        self.items.append(record)
        self.path.write_text(json.dumps(self.items, indent=2, ensure_ascii=False))

    def ideas(self) -> list[dict]:
        return [r["idea"] for r in self.items]
