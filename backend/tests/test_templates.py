import pytest

from octavera.generator import (ALLOWED_CLASSES, GenerationError, disallowed_classes, pick_template, template_text,
                                validate_screen)

OK = """import 'package:flutter/material.dart';
import 'package:demo/store.dart';
import 'package:demo/l10n.dart';
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}
class _HomeScreenState extends State<HomeScreen> {
  bool loading = true;
  List<Habit> items = [];
  Future<void> _load() async {
    try { final r = await AppStore.instance.list('Habit'); items = r.map(Habit.fromJson).toList(); } catch (_) {} finally { if (mounted) setState(() => loading = false); }
  }
  @override
  Widget build(BuildContext context) => Scaffold(appBar: AppBar(title: Text(tr(context, 'Home', 'الرئيسية'))),
    body: Padding(padding: const EdgeInsetsDirectional.all(16), child: Column(children: [Card(child: ListTile(title: Text(tr(context, 'x', 'س')))), const SizedBox(height: 8), Habit(name: 'a').toWidget()])));
}
"""


def test_allowed_screen_passes_with_model_names():
    assert validate_screen(OK, "HomeScreen", "demo", [], bilingual=True, model_names={"Habit"})


def test_invented_widget_is_rejected_with_its_name():
    bad = OK.replace("Card(child:", "MagicGlassPanel(child:")
    with pytest.raises(GenerationError, match="MagicGlassPanel"):
        validate_screen(bad, "HomeScreen", "demo", [], bilingual=True, model_names={"Habit"})


def test_own_declared_classes_and_models_are_allowed():
    code = "class Tile extends StatelessWidget { Widget build(c) => Tile(); }\nvar x = Habit(a: 1);"
    assert disallowed_classes(code, {"Habit"}) == []
    assert disallowed_classes("var x = Mystery(1);", set()) == ["Mystery"]


def test_names_inside_strings_do_not_count():
    assert disallowed_classes("var t = Text('FancyThing(1) here');", set()) == []


def test_without_model_names_check_is_off():
    assert validate_screen(OK.replace("Card(child:", "MagicGlassPanel(child:"), "HomeScreen", "demo", [], bilingual=True)


def test_template_choice():
    assert pick_template({"id": "add_habit", "name": "Add habit", "purpose": "create a habit", "elements": []}) == "form"
    assert pick_template({"id": "stats", "name": "Stats", "purpose": "overview of progress", "elements": []}) == "dashboard"
    assert pick_template({"id": "x", "name": "Y", "purpose": "z", "elements": []}) == "list"
    assert "layout" in template_text({"id": "x", "name": "Y", "purpose": "z", "elements": []})
    assert "Scaffold" in ALLOWED_CLASSES
