import json

import pytest

from octavera.generator import GenerationError
from octavera.improve import apply, bump_pubspec, improvable_files, propose
from octavera.providers.base import ProviderResponse

PLAN = {"name": "Demo", "category": "app", "prd": {"summary": "A small demo app for tests."}, "user_stories": [{"i_want": "to add a thing"}],
        "architecture": {"dependencies": ["shared_preferences"], "data_models": []}}
SCREEN = """import 'package:flutter/material.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _S();
}

class _S extends State<HomeScreen> {
  @override
  Widget build(BuildContext context) => const Scaffold(body: Text('hi'));
}
"""
FILES = {"lib/screens/home_screen.dart": SCREEN, "lib/main.dart": "x", "pubspec.yaml": "version: 0.1.0+1\n"}


class R:
    usage_log: list = []

    def __init__(self, answers):
        self.a = list(answers)

    def generate(self, req):
        return ProviderResponse(text=self.a.pop(0), provider="f", model="f")


def test_improvable_files_apps_and_games():
    assert improvable_files(PLAN, FILES) == ["lib/screens/home_screen.dart"]
    g = {"category": "game"}
    assert improvable_files(g, {"lib/game/app_game.dart": "x", "lib/game/game_logic.dart": "y"}) == ["lib/game/app_game.dart"]


def test_propose_filters_to_allowed_files():
    ans = json.dumps({"improvements": [{"file": "lib/screens/home_screen.dart", "change": "Show an empty state when the list is empty."},
                                       {"file": "pubspec.yaml", "change": "Change the version number to something else."},
                                       {"file": "lib/screens/home_screen.dart", "change": "short"}]})
    out = propose(R([ans]), PLAN, FILES, "")
    assert out == [{"file": "lib/screens/home_screen.dart", "change": "Show an empty state when the list is empty."}]


def test_propose_gives_up_after_three_bad_answers():
    assert propose(R(["no", "no", "no"]), PLAN, FILES, "") == []


def test_apply_keeps_original_when_rewrite_is_rejected():
    items = [{"file": "lib/screens/home_screen.dart", "change": "Add an empty state."}]
    new, log = apply(R(["not dart at all"]), PLAN, FILES, "demo", items)
    assert new["lib/screens/home_screen.dart"] == SCREEN and log[0]["applied"] is False


def test_apply_accepts_valid_rewrite():
    better = SCREEN.replace("'hi'", "'hello'")
    new, log = apply(R([better]), PLAN, FILES, "demo", [{"file": "lib/screens/home_screen.dart", "change": "Say hello instead."}])
    assert "hello" in new["lib/screens/home_screen.dart"] and log[0]["applied"] is True
    assert FILES["lib/screens/home_screen.dart"] == SCREEN  # baseline untouched


def test_bump_pubspec():
    assert bump_pubspec("name: a\nversion: 0.1.0+1\nx: 1\n") == ("name: a\nversion: 0.1.1+2\nx: 1\n", "0.1.1")
    with pytest.raises(GenerationError):
        bump_pubspec("name: a\n")


def test_screens_may_import_dart_async_for_timers():
    from octavera.generator import validate_screen
    src = "import 'dart:async';\n" + SCREEN.replace("'hi'", "'hello timer'") + "// padding " + "x" * 200
    assert "dart:async" in validate_screen(src, "HomeScreen", "demo", [])
    with pytest.raises(GenerationError):
        validate_screen(src.replace("dart:async", "dart:io"), "HomeScreen", "demo", [])


def test_weak_spots_and_outline():
    from octavera.improve import screen_outline, weak_spots
    src = "import 'x';\nListView(children: []); TextField(); onPressed: () {}; Text('Add habit')"
    f = {"lib/screens/a_screen.dart": src}
    w = weak_spots(f, list(f))
    assert "no empty state" in w and "not checked" in w and "no feedback" in w
    assert "Add habit" in screen_outline(f, list(f))


def test_propose_rejects_lint_changes():
    ans = json.dumps({"improvements": [{"file": "lib/screens/home_screen.dart", "change": "Remove the unused import at the top."}]})
    assert propose(R([ans, ans, ans]), PLAN, FILES, "") == []
