"""M4 planning and generation: fake providers, no network. The fake screens are
test fixtures; real AI output is exercised by the plan-trial workflow."""
import json

import pytest

from octavera.generator import GenerationError, gen_model, generate_project, pascal, snake, validate_screen
from octavera.planning import PlanError, plan_project, validate_architecture, validate_screens, validate_stories
from octavera.providers.base import OutboundGuard, ProviderRequest, ProviderResponse, ProviderRouter

IDEA = {"id": "idea-1", "name": "Micro Habit", "description": "Track tiny habits offline.", "problem": "People quit big goals.",
        "audience": "students", "features": ["one tap log", "streaks"]}

PRD = {"summary": "A small offline habit tracker for tiny daily actions.", "goals": ["log fast"], "non_goals": [],
       "functional_requirements": ["add habit", "log habit", "see streak"], "non_functional_requirements": ["offline"]}
STORIES = {"stories": [{"as_a": "user", "i_want": f"x{i}", "so_that": "y", "acceptance": ["works"]} for i in range(3)]}
SCREENS = {"screens": [{"id": "home", "name": "Home", "purpose": "list", "elements": ["list"], "navigates_to": ["add_habit"]},
                       {"id": "add_habit", "name": "Add", "purpose": "add", "elements": ["field"], "navigates_to": []}]}
ARCH = {"data_models": [{"name": "Habit", "fields": [{"name": "title", "type": "String"}, {"name": "done", "type": "bool"}]}],
        "dependencies": ["shared_preferences"], "notes": "local"}

SCREEN_SRC = """import 'package:flutter/material.dart';
import 'package:micro_habit/l10n.dart';
import 'package:micro_habit/store.dart';

class {cls} extends StatefulWidget {{
  const {cls}({{super.key}});
  @override
  State<{cls}> createState() => _S();
}}

class _S extends State<{cls}> {{
  List<Map<String, dynamic>> items = [];
  bool loading = true;
  @override
  void initState() {{
    super.initState();
    _load();
  }}
  Future<void> _load() async {{
    try {{
      final v = await AppStore.instance.list('Habit');
      if (mounted) setState(() => items = v);
    }} catch (_) {{
      items = [];
    }} finally {{
      if (mounted) setState(() => loading = false);
    }}
  }}
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(tr(context, 't', 'العادات'))),
        body: ListView(children: [for (final i in items) Text('${{i['title']}}')]),
      );
}}
"""


def router(by_manager=None, screen_text=None):
    class Fake:
        name = "fake"

        def generate(self, req: ProviderRequest, timeout_s: float):
            if req.manager == "development" and "Translate these short app UI texts" in req.instruction:
                return ProviderResponse("fake", "m", 'Sure: {"0": {"fr": "Habitudes", "es": "Hábitos", "tr": "Alışkanlıklar"}, "9": {"fr": "x"}}', 1, 1)
            if req.manager == "development":
                cls = req.instruction.split("Class: `class ")[1].split(" ")[0] if "Class: `class " in req.instruction else "HomeScreen"
                return ProviderResponse("fake", "m", screen_text or SCREEN_SRC.format(cls=cls), 1, 1)
            return ProviderResponse("fake", "m", json.dumps(by_manager[req.manager]), 1, 1)

    return ProviderRouter(providers=[Fake()], guard=OutboundGuard(), retries=0)


def test_plan_with_all_steps():
    class Fake:
        name = "fake"
        n = 0

        def generate(self, req, timeout_s):
            body = {"business": [PRD, STORIES], "creative": [SCREENS], "cto": [ARCH]}[req.manager]
            Fake.n += 1
            for b in body:
                key = "summary" if "summary" in b else ("stories" if "stories" in b else ("screens" if "screens" in b else "data_models"))
                if key in ("summary",) and "product requirements" in req.instruction:
                    return ProviderResponse("f", "m", json.dumps(b), 1, 1)
                if key == "stories" and "user stories" in req.instruction:
                    return ProviderResponse("f", "m", json.dumps(b), 1, 1)
                if key in ("screens", "data_models"):
                    return ProviderResponse("f", "m", json.dumps(b), 1, 1)
            raise AssertionError("no payload")

    plan = plan_project(ProviderRouter(providers=[Fake()], guard=OutboundGuard(), retries=0), IDEA)
    assert [s["id"] for s in plan["user_stories"]] == ["US-1", "US-2", "US-3"]
    assert plan["architecture"]["data_models"][0]["fields"][0]["name"] == "id"  # id added by code
    assert plan["architecture"]["dependencies"] == ["shared_preferences"]


def test_screens_reject_unknown_navigation_and_unreachable():
    bad = json.loads(json.dumps(SCREENS)); bad["screens"][0]["navigates_to"] = ["nowhere"]
    with pytest.raises(PlanError):
        validate_screens(bad)
    orphan = json.loads(json.dumps(SCREENS)); orphan["screens"][0]["navigates_to"] = []
    with pytest.raises(PlanError):
        validate_screens(orphan)


def test_architecture_rejects_unlisted_dependency_and_bad_type():
    a = json.loads(json.dumps(ARCH)); a["dependencies"] = ["http"]
    with pytest.raises(PlanError):
        validate_architecture(a)
    a = json.loads(json.dumps(ARCH)); a["data_models"][0]["fields"][0]["type"] = "Map"
    with pytest.raises(PlanError):
        validate_architecture(a)


def test_stories_need_three():
    with pytest.raises(PlanError):
        validate_stories({"stories": STORIES["stories"][:2]})


def test_gen_model_dart():
    m = validate_architecture(ARCH)["data_models"][0]
    d = gen_model(m)
    assert "class Habit" in d and "factory Habit.fromJson" in d and "'done': done" in d


def test_screen_validation_rejects_bad_code():
    ok = SCREEN_SRC.format(cls="HomeScreen")
    assert validate_screen(ok, "HomeScreen", "micro_habit", ["shared_preferences"])
    for bad in (ok.replace("package:micro_habit/store.dart", "dart:io"), ok + "\nconst u = 'https://x.y';",
                ok.replace("const HomeScreen({super.key});", ""), ok.replace("}", "", 1), "```dart\nshort\n```"):
        with pytest.raises(GenerationError):
            validate_screen(bad, "HomeScreen", "micro_habit", ["shared_preferences"])


def test_screen_audio_does_not_trigger_dio_ban():
    """Regression (Dec 5, runs 47563648681/47563860638): "audio" contains "dio";
    an audio-cue screen must pass, a real dio import must still fail."""
    ok = SCREEN_SRC.format(cls="HomeScreen")
    audio = ok.replace(
        "List<Map<String, dynamic>> items = [];",
        "List<Map<String, dynamic>> items = [];\n  double _audioFrequency = 440; // Audio chime")
    assert "audio" in validate_screen(audio, "HomeScreen", "micro_habit", ["shared_preferences"])
    for bad in (audio + "\nimport 'package:dio/dio.dart';", audio + "\nfinal d = Dio();"):
        with pytest.raises(GenerationError):
            validate_screen(bad, "HomeScreen", "micro_habit", ["shared_preferences"])


def test_generate_project_files():
    plan = plan_project_fixed()
    files = generate_project(router(), plan)
    assert {"pubspec.yaml", "lib/main.dart", "lib/store.dart", "lib/models/habit.dart", "lib/screens/home_screen.dart",
            "lib/screens/add_habit_screen.dart", "test/widget_test.dart"} <= set(files)
    assert "'/add_habit': (_) => const AddHabitScreen()" in files["lib/main.dart"]
    assert "name: micro_habit" in files["pubspec.yaml"]
    assert snake("Micro Habit!") == "micro_habit" and pascal("add_habit") == "AddHabit"


def test_bilingual_rules_and_branding_files():
    from octavera.generator import BILINGUAL_RULES
    ok = SCREEN_SRC.format(cls="HomeScreen")
    assert validate_screen(ok, "HomeScreen", "micro_habit", ["shared_preferences"], bilingual=True)
    no_ar = ok.replace("العادات", "Habits")
    no_tr = ok.replace("import 'package:micro_habit/l10n.dart';\n", "").replace("tr(context, 't', 'العادات')", "'t'")
    for bad in (no_ar, no_tr):
        with pytest.raises(GenerationError):
            validate_screen(bad, "HomeScreen", "micro_habit", ["shared_preferences"], bilingual=True)
        assert validate_screen(bad, "HomeScreen", "micro_habit", ["shared_preferences"])  # plain mode stays as before
    assert "tr(context" in BILINGUAL_RULES and "colorScheme" in BILINGUAL_RULES
    files = generate_project(router(), plan_project_fixed())
    assert "String tr(BuildContext" in files["lib/l10n.dart"]
    assert "ColorScheme.fromSeed" in files["lib/theme.dart"] and "darkTheme()" in files["lib/theme.dart"]
    main = files["lib/main.dart"]
    assert "navigatorKey: appNavKey" in main and "Locale(c)" in main and "GlobalMaterialLocalizations.delegate" in main and "themeMode: ThemeMode.system" in main
    assert "flutter_localizations:" in files["pubspec.yaml"]
    assert files["lib/theme.dart"] == generate_project(router(), plan_project_fixed())["lib/theme.dart"]  # stable colour per name


def test_intl_has_no_own_range_next_to_flutter_localizations():
    from octavera.generator import gen_pubspec
    plan = plan_project_fixed()
    plan["architecture"]["dependencies"] = ["shared_preferences", "intl"]
    assert "  intl: any" in gen_pubspec("micro_habit", plan)


def test_generate_fails_loudly_on_invalid_screen():
    with pytest.raises(GenerationError):
        generate_project(router(screen_text="not dart at all " * 20), plan_project_fixed())


def plan_project_fixed():
    return {"name": "Micro Habit", "prd": PRD, "user_stories": [], "screens": validate_screens(SCREENS),
            "architecture": validate_architecture(ARCH)}


def test_validator_rejects_file_class_even_without_import():
    ok = SCREEN_SRC.format(cls="HomeScreen")
    bad = ok.replace("items = v", "items = v").replace("List<Map<String, dynamic>> items = [];", "List<Map<String, dynamic>> items = [];\n  void x() { File('a'); }")
    with pytest.raises(GenerationError):
        validate_screen(bad, "HomeScreen", "micro_habit", ["shared_preferences"])


def test_parse_analyzer_errors_and_repair_round():
    from octavera.generator import parse_analyzer_errors, repair_files
    text = ("  error \u2022 The method 'File' isn't defined \u2022 lib/screens/home_screen.dart:7:3 \u2022 undefined_method\n"
            "   info \u2022 something \u2022 lib/screens/home_screen.dart:1:1 \u2022 x\n"
            "warning \u2022 Unused import \u2022 lib/screens/home_screen.dart:2:8 \u2022 unused_import\n")
    assert parse_analyzer_errors(text) == {"lib/screens/home_screen.dart": ["line 7: The method 'File' isn't defined"]}
    plan = plan_project_fixed()
    files = generate_project(router(), plan)
    fixed = SCREEN_SRC.format(cls="HomeScreen").replace("'t'", "'fixed'")
    assert repair_files(router(screen_text=fixed), plan, files, text) == ["lib/screens/home_screen.dart"]
    assert "fixed" in files["lib/screens/home_screen.dart"]
    # a rejected repair leaves the file unchanged
    before = files["lib/screens/home_screen.dart"]
    assert repair_files(router(screen_text="nope " * 80), plan, files, text) == [] and files["lib/screens/home_screen.dart"] == before


def test_json_wrapped_in_prose_is_accepted_and_retry_count():
    from octavera.planning import _json
    assert _json("Here you go:\n```json\n{\"a\": 1}\n```\nDone.") == {"a": 1}
    with pytest.raises(Exception):
        _json("no json here")


def test_generated_model_tests_cover_every_model():
    from octavera.generator import gen_model_tests
    plan = plan_project_fixed()
    src = gen_model_tests("micro_habit", plan)
    assert "Habit survives a JSON round trip" in src and "package:micro_habit/models/habit.dart" in src
    assert "DateTime.utc" not in src  # no DateTime field in this fixture


def test_snake_arabic_names_get_distinct_hash_ids():
    a, b = snake("روتين صغير"), snake("عادات يومية")
    assert a != b and a.startswith("app_") and len(a) <= 30 and all(c.isascii() and (c.isalnum() or c == "_") for c in a)
    assert snake("روتين صغير") == a  # stable
    assert snake("MicroRoutine") == "microroutine"  # ascii names unchanged


def test_store_is_schema_versioned():
    from octavera.generator import schema_version
    plan = plan_project_fixed()
    files = generate_project(router(), plan)
    v = schema_version(plan)
    assert f"schema = '{v}'" in files["lib/store.dart"] and "catch (_)" in files["lib/store.dart"]
    plan["architecture"]["data_models"][0]["fields"].append({"name": "extra", "type": "int"})
    assert schema_version(plan) != v


def test_validator_requires_try_catch_finally_around_store():
    ok = SCREEN_SRC.format(cls="HomeScreen")
    bad = ok.replace("finally", "catch (_) {} finally_x").replace("} finally_x {", "}")
    bad = ok.replace("    } finally {\n      if (mounted) setState(() => loading = false);\n    }", "    }")
    assert "finally" not in bad
    with pytest.raises(GenerationError):
        validate_screen(bad, "HomeScreen", "micro_habit", ["shared_preferences"])


def test_five_languages_with_translation_table_and_fallback():
    from octavera.generator import LANGS, extract_strings, gen_l10n
    assert list(LANGS) == ["ar", "en", "fr", "es", "tr"]
    files = generate_project(router(), plan_project_fixed())
    assert extract_strings(files) == ["t"]  # only the English text of tr(...)
    l10n = files["lib/l10n.dart"]
    assert "'fr': {'t': 'Habitudes'}" in l10n and "'es': {'t': 'Hábitos'}" in l10n and "'tr': {'t': 'Alışkanlıklar'}" in l10n
    main = files["lib/main.dart"]
    assert "LanguagePickerScreen()" in main and "Lang.load()" in main and "LanguageButton" in main
    assert "app_language" in l10n and "الاختيار" not in l10n and "اختر اللغة" in l10n
    # a failing translation call never fails the build: empty tables, English fallback in tr()
    from octavera.generator import refresh_l10n
    class Boom:
        def generate(self, req): raise RuntimeError("down")
    f2 = dict(files)
    refresh_l10n(Boom(), plan_project_fixed(), f2)
    assert "'fr': {}" in f2["lib/l10n.dart"] and "return (t == null || t.isEmpty) ? en : t;" in f2["lib/l10n.dart"]
    assert "'it'" not in gen_l10n({"it": {"a": "b"}})
    assert gen_l10n({"fr": {"it's $5": "c'est \\$5"}}).count("\\'") >= 2  # quotes and dollars are escaped for Dart
