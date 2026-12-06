import json

import pytest

from octavera.gamegen import (GameSpecError, gen_game_pubspec, gen_game_screen, gen_menu_screen, gen_simulation_test, generate_game_project,
                              validate_app_game, validate_game_logic, validate_game_spec, validate_game_tests)
from octavera.generator import GenerationError, generate_project
from octavera.knowledge import FLAME_API, FLAME_VERSION
from octavera.planning import GAME_SCREENS, plan_project
from octavera.providers.base import ProviderResponse
from game_dart_fixture import GAME, LOGIC, SPEC, TESTS

PKG = "demo_game"


class FakeRouter:
    usage_log: list = []

    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = []

    def generate(self, req):
        self.calls.append(req.instruction)
        a = self.answers.pop(0)
        return ProviderResponse(text=a, provider="fake", model="fake")


def plan(extra=None):
    p = {"name": "Dodge Demo", "category": "game", "prd": {"summary": "A small dodge game for phones, offline."},
         "screens": GAME_SCREENS, "architecture": {"dependencies": ["flame", "shared_preferences"], "data_models": []}, "game": SPEC}
    return p | (extra or {})


def test_spec_validation():
    assert validate_game_spec(SPEC)["mechanic"] == "dodge"
    for bad in (dict(SPEC, mechanic="chess"), dict(SPEC, controls="mouse"), dict(SPEC, goal=""), dict(SPEC, entities=["x"]), "no"):
        with pytest.raises(GameSpecError):
            validate_game_spec(bad)


def test_logic_validator():
    assert validate_game_logic(LOGIC).endswith("\n")
    with pytest.raises(GenerationError):
        validate_game_logic(LOGIC.replace("import 'dart:math';", "import 'package:flutter/material.dart';\nimport 'dart:math';"))
    with pytest.raises(GenerationError):
        validate_game_logic(LOGIC.replace("void reset()", "void restart()"))
    with pytest.raises(GenerationError):
        validate_game_logic(LOGIC.replace("GameLogic({int seed = 1})", "GameLogic()"))
    with pytest.raises(GenerationError):
        validate_game_logic(LOGIC + "\n// SpriteComponent\n")


def test_game_validator():
    g = GAME.replace("PKG", PKG)
    assert validate_app_game(g, PKG)
    for bad in (g.replace("extends FlameGame", "extends Component"), g.replace("required this.onGameOver", "this.onGameOver"),
                g.replace("logic.step(dt);", ""), g.replace("onGameOver(logic.score);", ""),
                g.replace("import 'package:flame/game.dart';", "import 'package:flame/game.dart';\nimport 'dart:io';"),
                g.replace("PanDetector", "TapDetector"), g.replace("GameLogic()", "GameLogic(seed: 1)")):
        with pytest.raises(GenerationError):
            validate_app_game(bad, PKG)


def test_tests_validator():
    t = TESTS.replace("PKG", PKG)
    assert validate_game_tests(t, PKG)
    with pytest.raises(GenerationError):
        validate_game_tests(t.replace("expect(", "check("), PKG)
    with pytest.raises(GenerationError):
        validate_game_tests("import 'package:flutter_test/flutter_test.dart';\nvoid main(){ test('a',(){expect(1,1);}); }" + " " * 300, PKG)


def test_flame_rules_pinned_and_forbid_invented_calls():
    assert FLAME_VERSION == "1.38.2" and "flame: 1.38.2" in gen_game_pubspec(PKG, plan())
    assert "TapDetector" in FLAME_API and "Do NOT use" in FLAME_API


def test_shell_files_are_deterministic_and_escape_text():
    p = plan({"name": "Bob's $Game"})
    menu = gen_menu_screen(PKG, p)
    assert "Bob\\'s \\$Game" in menu and "play_button" in menu
    assert "again_button" in gen_game_screen(PKG, p)
    assert "reset returns to the start state" in gen_simulation_test(PKG, p)


def test_generate_game_project_files_and_retry():
    r = FakeRouter([LOGIC, "not dart", GAME.replace("PKG", "dodge_demo"), TESTS.replace("PKG", "dodge_demo")])
    files = generate_project(r, plan())
    assert set(files) >= {"lib/game/game_logic.dart", "lib/game/app_game.dart", "test/game_logic_test.dart", "test/simulation_test.dart",
                          "lib/screens/menu_screen.dart", "lib/screens/game_screen.dart", "pubspec.yaml"}
    assert len(r.calls) == 4 and "was rejected" in r.calls[2]
    assert "GameLogic" in r.calls[1] and "class GameLogic" in r.calls[1]  # game call receives the real logic source


def test_generate_fails_loudly_after_three_bad_answers():
    r = FakeRouter(["bad", "bad", "bad"])
    with pytest.raises(GenerationError):
        generate_game_project(r, plan())


def _ok(txt):
    return txt


def test_plan_project_routes_games_by_category():
    idea = {"id": "i1", "name": "Dodge Demo", "description": "d", "problem": "p", "audience": "a", "features": ["f"], "category": "simple_game"}
    prd = {"summary": "A small dodge game for phones that works offline.", "goals": ["g"], "non_goals": [], "functional_requirements": ["a", "b", "c"],
           "non_functional_requirements": ["n"]}
    stories = {"stories": [{"as_a": "p", "i_want": "w", "so_that": "s", "acceptance": ["x"]}] * 3}
    r = FakeRouter([json.dumps(prd), json.dumps(stories), json.dumps(SPEC)])
    out = plan_project(r, idea)
    assert out["category"] == "game" and out["screens"] == GAME_SCREENS and out["architecture"]["dependencies"] == ["flame", "shared_preferences"]
    assert out["game"]["mechanic"] == "dodge"


def test_plan_project_game_spec_invalid_fails():
    idea = {"name": "Dodge Demo", "description": "d", "problem": "p", "audience": "a", "features": ["f"], "category": "simple_game"}
    prd = {"summary": "A small dodge game for phones that works offline.", "goals": ["g"], "non_goals": [], "functional_requirements": ["a", "b", "c"],
           "non_functional_requirements": ["n"]}
    stories = {"stories": [{"as_a": "p", "i_want": "w", "so_that": "s", "acceptance": ["x"]}] * 3}
    from octavera.planning import PlanError
    r = FakeRouter([json.dumps(prd), json.dumps(stories)] + [json.dumps(dict(SPEC, mechanic="chess"))] * 3)
    with pytest.raises(PlanError):
        plan_project(r, idea)
