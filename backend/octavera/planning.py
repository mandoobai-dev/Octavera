"""Milestone 4, steps 1-4 of the generation engine (plan sec. 8): product
requirements, user stories with acceptance criteria, screen specs with the
navigation flow, and architecture with data models. Every part is written by a
real provider call and then VALIDATED by code (schema, ids, navigation targets,
allowed dependencies). Invalid output is retried once, then the step fails
loudly. Nothing is filled in by guessing."""
from __future__ import annotations

import json
import re

from .providers.base import AllProvidersUnavailable, ProviderError, ProviderRequest, ProviderRouter

ALLOWED_DEPS = ("shared_preferences", "intl", "uuid", "path_provider")
FIELD_TYPES = ("String", "int", "double", "bool", "DateTime")
ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9]{1,30}$")


class PlanError(ValueError):
    pass


def _json(text: str) -> dict:
    t = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    if not t.startswith("{") and "{" in t and "}" in t:  # prose around the JSON object
        t = t[t.index("{"):t.rindex("}") + 1]
    try:
        d = json.loads(t)
    except ValueError:
        raise ProviderError("plan: answer was not JSON") from None
    if not isinstance(d, dict):
        raise ProviderError("plan: answer was not an object")
    return d


def _strs(v, name, lo=1, hi=12) -> list[str]:
    if not isinstance(v, list) or not (lo <= len(v) <= hi) or not all(isinstance(x, str) and x.strip() for x in v):
        raise PlanError(f"bad {name}")
    return [" ".join(x.split())[:300] for x in v]


def validate_prd(d: dict) -> dict:
    s = d.get("summary")
    if not isinstance(s, str) or len(s.strip()) < 20:
        raise PlanError("bad summary")
    return {"summary": " ".join(s.split())[:800], "goals": _strs(d.get("goals"), "goals"),
            "non_goals": _strs(d.get("non_goals"), "non_goals", 0, 8),
            "functional_requirements": _strs(d.get("functional_requirements"), "functional_requirements", 3, 15),
            "non_functional_requirements": _strs(d.get("non_functional_requirements"), "non_functional_requirements", 1, 10)}


def validate_stories(d: dict) -> list[dict]:
    items = d.get("stories")
    if not isinstance(items, list) or not (3 <= len(items) <= 15):
        raise PlanError("need 3-15 stories")
    out = []
    for i, s in enumerate(items, 1):
        if not isinstance(s, dict) or not all(isinstance(s.get(k), str) and s[k].strip() for k in ("as_a", "i_want", "so_that")):
            raise PlanError("bad story")
        out.append({"id": f"US-{i}", "as_a": s["as_a"][:200], "i_want": s["i_want"][:300], "so_that": s["so_that"][:300],
                    "acceptance": _strs(s.get("acceptance"), "acceptance", 1, 6)})
    return out


def validate_screens(d: dict) -> list[dict]:
    items = d.get("screens")
    if not isinstance(items, list) or not (2 <= len(items) <= 8):
        raise PlanError("need 2-8 screens")
    ids = []
    for s in items:
        if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not ID_RE.match(s["id"]):
            raise PlanError("bad screen id")
        ids.append(s["id"])
    if len(set(ids)) != len(ids):
        raise PlanError("duplicate screen id")
    out = []
    for s in items:
        nav = s.get("navigates_to", [])
        if not isinstance(nav, list) or any(n not in ids or n == s["id"] for n in nav):
            raise PlanError("navigation points to an unknown screen")
        if not isinstance(s.get("name"), str) or not isinstance(s.get("purpose"), str) or not s["name"].strip():
            raise PlanError("bad screen name or purpose")
        out.append({"id": s["id"], "name": s["name"][:60], "purpose": s["purpose"][:300],
                    "elements": _strs(s.get("elements"), "elements", 1, 12), "navigates_to": list(dict.fromkeys(nav))})
    # every screen must be reachable from the first (home) screen
    seen, todo = set(), [ids[0]]
    by = {s["id"]: s for s in out}
    while todo:
        c = todo.pop()
        if c not in seen:
            seen.add(c)
            todo += by[c]["navigates_to"]
    if len(seen) != len(ids):
        raise PlanError("some screens are unreachable from the home screen")
    return out


def validate_architecture(d: dict) -> dict:
    models = d.get("data_models")
    if not isinstance(models, list) or not (1 <= len(models) <= 5):
        raise PlanError("need 1-5 data models")
    out_models, names = [], set()
    for m in models:
        if not isinstance(m, dict) or not isinstance(m.get("name"), str) or not NAME_RE.match(m["name"]) or m["name"] in names:
            raise PlanError("bad model name")
        names.add(m["name"])
        fields = m.get("fields")
        if not isinstance(fields, list) or not (1 <= len(fields) <= 12):
            raise PlanError("bad fields")
        fo, fn = [], set()
        for f in fields:
            if not isinstance(f, dict) or not isinstance(f.get("name"), str) or not re.match(r"^[a-z][A-Za-z0-9]{0,30}$", f["name"]) \
                    or f["name"] in fn or f.get("type") not in FIELD_TYPES:
                raise PlanError("bad field")
            fn.add(f["name"])
            fo.append({"name": f["name"], "type": f["type"]})
        if "id" not in fn:
            fo.insert(0, {"name": "id", "type": "String"})
        out_models.append({"name": m["name"], "fields": fo})
    deps = d.get("dependencies", [])
    if not isinstance(deps, list) or any(x not in ALLOWED_DEPS for x in deps):
        raise PlanError("dependency outside the allowed list")
    notes = d.get("notes", "")
    return {"state_management": "setState", "storage": "shared_preferences (local JSON, offline)",
            "data_models": out_models, "dependencies": sorted(set(deps) | {"shared_preferences"}),
            "notes": notes[:600] if isinstance(notes, str) else ""}


_BASE = 'Answer with JSON only, no other text. No personal data, no URLs. App idea (from input): do not invent facts about users.'
_I = {
    "prd": ('{base}\nWrite the product requirements for this Android app (Flutter, fully offline, free).\n'
            '{{"summary": "<3 sentences>", "goals": ["..."], "non_goals": ["..."], '
            '"functional_requirements": ["...3-12"], "non_functional_requirements": ["..."]}}'),
    "stories": ('{base}\nWrite user stories with acceptance criteria for the app below.\n'
                '{{"stories": [{{"as_a": "...", "i_want": "...", "so_that": "...", "acceptance": ["...1-4"]}}]}}\n'
                'Requirements already defined: {ctx}'),
    "screens": ('{base}\nDesign 3 to 6 screens and the navigation flow. The first screen is the home screen and every '
                'other screen must be reachable from it. ids are snake_case.\n'
                '{{"screens": [{{"id": "home", "name": "...", "purpose": "...", "elements": ["..."], "navigates_to": ["<other screen id>"]}}]}}\n'
                'Context: {ctx}'),
    "architecture": ('{base}\nDefine the data models for local storage. Types allowed: String, int, double, bool, DateTime. '
                     'Model names are PascalCase, field names camelCase. Dependencies allowed: shared_preferences, intl, uuid, path_provider.\n'
                     '{{"data_models": [{{"name": "Habit", "fields": [{{"name": "title", "type": "String"}}]}}], '
                     '"dependencies": ["shared_preferences"], "notes": "<short architecture note>"}}\n'
                     'Context: {ctx}'),
}
_MANAGER = {"prd": "business", "stories": "business", "screens": "creative", "architecture": "cto"}
_VALID = {"prd": validate_prd, "stories": validate_stories, "screens": validate_screens, "architecture": validate_architecture}


def _step(router: ProviderRouter, key: str, idea_text: str, ctx: str):
    instruction = _I[key].format(base=_BASE, ctx=ctx[:1500])
    err: Exception | None = None
    for _ in range(3):
        try:
            resp = router.generate(ProviderRequest(manager=_MANAGER[key], idea_text=idea_text[:900],
                                                   instruction=instruction, max_output_tokens=6000))
            return _VALID[key](_json(resp.text))
        except (PlanError, ProviderError, AllProvidersUnavailable) as e:
            err = e
            instruction += f"\nYour previous answer was invalid ({e}). JSON only, compact, exactly the schema above."
    raise PlanError(f"{key}: {err}")


def plan_project(router: ProviderRouter, idea: dict) -> dict:
    """Steps 1-4. `idea` is a validated idea from discovery (generic text only)."""
    text = f"{idea['name']}: {idea['description']} Problem: {idea['problem']} Audience: {idea['audience']} Features: {'; '.join(idea['features'])}"
    prd = _step(router, "prd", text, "")
    stories = _step(router, "stories", text, json.dumps(prd["functional_requirements"]))
    screens = _step(router, "screens", text, json.dumps({"requirements": prd["functional_requirements"], "stories": [s["i_want"] for s in stories]}))
    arch = _step(router, "architecture", text, json.dumps({"requirements": prd["functional_requirements"], "screens": [s["name"] for s in screens]}))
    return {"idea_id": idea.get("id"), "name": idea["name"], "prd": prd, "user_stories": stories, "screens": screens, "architecture": arch}
