from octavera.flaws import find_flaws, flaw_report
from octavera.planning import GAME_SCREENS

APP = {"name": "Habit X", "category": "app",
       "screens": [{"id": "home"}, {"id": "stats"}],
       "architecture": {"data_models": [{"name": "habit"}, {"name": "log_entry"}], "dependencies": ["shared_preferences"]}}


def files(**kw):
    base = {"lib/screens/home_screen.dart": "class HomeScreen { Habit h; var s = 'streak'; onPressed: () {}, }",
            "lib/screens/stats_screen.dart": "class StatsScreen {}", "lib/store.dart": "", "lib/main.dart": "StatsScreen("}
    return base | kw


def test_finds_dead_button_unreachable_screen_unused_model_and_streak():
    f = find_flaws(APP, files())
    msgs = "\n".join(f["lib/screens/home_screen.dart"])
    assert "dead control" in msgs and "'stats' is never reachable" in msgs and "LogEntry is never used" in msgs and "no dates" in msgs
    assert "lib/screens/home_screen.dart" in flaw_report(f)


def test_clean_project_has_no_flaws():
    ok = files(**{"lib/screens/home_screen.dart": "Habit LogEntry DateTime streak Navigator.pushNamed(context, '/stats'); onPressed: _save,"})
    assert find_flaws(APP, ok) == {}


def test_game_only_checks_dead_controls():
    p = {"name": "G", "category": "game", "screens": GAME_SCREENS, "architecture": {"data_models": []}}
    f = find_flaws(p, {"lib/screens/menu_screen.dart": "onTap: null,"})
    assert "dead control" in f["lib/screens/menu_screen.dart"][0]
