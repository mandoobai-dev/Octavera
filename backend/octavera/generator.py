"""Milestone 4, steps 5-6 (plan sec. 8): generate a real Flutter project from
an approved plan. CODE writes the scaffold, models, local store, routes and a
smoke test, so those parts are deterministic and consistent with the plan.
The Development Director (a real provider call) writes one screen file per
planned screen; each file is validated before it is accepted. Whether the
whole project compiles is decided by `flutter analyze` and `flutter test`
(run by the workflow), never assumed here."""
from __future__ import annotations

import hashlib
import json
import re

from .planning import ALLOWED_DEPS
from .providers.base import AllProvidersUnavailable, ProviderError, ProviderRequest, ProviderRouter

DEP_VERSIONS = {"flame": "1.38.2", "shared_preferences": "^2.2.0", "intl": "^0.19.0", "uuid": "^4.0.0", "path_provider": "^2.1.0"}
FORBIDDEN = ("dart:io", "dart:html", "package:http", "http://", "https://", "Platform.", "api_key", "apiKey", "secret", "password")
# The dio package, matched as a whole word only: a plain substring check also
# fires inside "audio", which killed a real audio-cue app build (user report,
# Dec 5, Actions runs 47563648681 and 47563860638).
_DIO_RE = re.compile(r"(?<![A-Za-z0-9_])dio(?![A-Za-z0-9_])", re.IGNORECASE)


class GenerationError(ValueError):
    pass


def snake(name: str) -> str:
    """Dart package id from an app name. A name with letters outside a-z (for example Arabic) gets a short hash of
    the full name, so two different Arabic names never collapse to the same id (and the same phone package)."""
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if not s or not s[0].isalpha():
        s = "app_" + s
    if any(c.isalpha() and not c.isascii() for c in name):
        h = hashlib.sha1(name.strip().encode("utf-8")).hexdigest()[:6]
        return (s.rstrip("_")[:23] + "_" + h).replace("app__", "app_")
    return s[:30]


def pascal(sid: str) -> str:
    return "".join(p.capitalize() for p in sid.split("_"))


def camel_file(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


# ----------------------------- deterministic parts -------------------------

def gen_model(m: dict) -> str:
    f = m["fields"]
    lines = [f"class {m['name']} {{"]
    lines += [f"  final {x['type']} {x['name']};" for x in f]
    lines.append(f"  const {m['name']}({{" + ", ".join(f"required this.{x['name']}" for x in f) + "});")

    def enc(x):
        return f"{x['name']}.toIso8601String()" if x["type"] == "DateTime" else x["name"]

    def dec(x):
        k = f"j['{x['name']}']"
        return {"DateTime": f"DateTime.parse({k} as String)", "double": f"({k} as num).toDouble()",
                "int": f"({k} as num).toInt()"}.get(x["type"], f"{k} as {x['type']}")
    lines.append("  Map<String, dynamic> toJson() => {" + ", ".join(f"'{x['name']}': {enc(x)}" for x in f) + "};")
    lines.append(f"  factory {m['name']}.fromJson(Map<String, dynamic> j) => {m['name']}(" + ", ".join(f"{x['name']}: {dec(x)}" for x in f) + ");")
    lines.append("}")
    return "\n".join(lines) + "\n"


STORE = """import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

/// Local-only storage: each model is a JSON list under its own key. The key carries a schema
/// version, so data written by another version of the app is never read (no crash, a clean start).
class AppStore {
  AppStore._();
  static final AppStore instance = AppStore._();
  static const String schema = '@@SCHEMA@@';

  String _key(String model) => '${model}_$schema';

  Future<List<Map<String, dynamic>>> list(String model) async {
    try {
      final p = await SharedPreferences.getInstance();
      final raw = p.getString(_key(model));
      if (raw == null) return [];
      final out = <Map<String, dynamic>>[];
      for (final e in jsonDecode(raw) as List) {
        if (e is Map) out.add(Map<String, dynamic>.from(e));
      }
      return out;
    } catch (_) {
      return [];
    }
  }

  Future<void> saveAll(String model, List<Map<String, dynamic>> items) async {
    final p = await SharedPreferences.getInstance();
    await p.setString(_key(model), jsonEncode(items));
  }
}
"""


def schema_version(plan: dict) -> str:
    """Short hash of every model name, field name and type: changes whenever the data shape changes."""
    shape = [[m["name"], [[f["name"], f["type"]] for f in m["fields"]]] for m in plan["architecture"]["data_models"]]
    return hashlib.sha1(json.dumps(shape, sort_keys=True).encode()).hexdigest()[:6]


def gen_store(plan: dict) -> str:
    return STORE.replace("@@SCHEMA@@", schema_version(plan))


_SEEDS = (0xFF0E7C86, 0xFF5B5BD6, 0xFF2E7D5B, 0xFFB5552B, 0xFF8E4585, 0xFF2F6DB5)


def seed_color(name: str) -> int:
    """Stable brand colour for an app, chosen from a fixed palette by its name."""
    return _SEEDS[sum(ord(c) for c in name) % len(_SEEDS)]


# Ar first, then English and three widely used languages (translated in one extra call per build).
LANGS = {"ar": "العربية", "en": "English", "fr": "Français", "es": "Español", "tr": "Türkçe"}
EXTRA_LANGS = ("fr", "es", "tr")
_LANG_NAMES = {"fr": "French", "es": "Spanish", "tr": "Turkish"}

L10N = """import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Supported languages, Arabic first.
const Map<String, String> kLangs = {@@LANGS@@};

/// The app navigator key: the language dialog opens on it, because its button sits above the Navigator.
final GlobalKey<NavigatorState> appNavKey = GlobalKey<NavigatorState>();

/// The language the user picked at first launch (null until picked).
class Lang {
  Lang._();
  static final ValueNotifier<String?> current = ValueNotifier<String?>(null);

  static Future<void> load() async {
    try {
      final p = await SharedPreferences.getInstance();
      final v = p.getString('app_language');
      current.value = (v != null && kLangs.containsKey(v)) ? v : null;
    } catch (_) {
      current.value = null;
    }
  }

  static Future<void> set(String code) async {
    current.value = code;
    try {
      final p = await SharedPreferences.getInstance();
      await p.setString('app_language', code);
    } catch (_) {}
  }
}

/// Translations for the languages beyond Arabic and English, keyed by the English text.
const Map<String, Map<String, String>> _t = {@@TABLE@@};

String _code(BuildContext context) {
  final c = Lang.current.value ?? Localizations.localeOf(context).languageCode;
  return kLangs.containsKey(c) ? c : 'en';
}

/// The text in the chosen language. A missing translation falls back to English.
String tr(BuildContext context, String en, String ar) {
  final c = _code(context);
  if (c == 'ar') return ar;
  if (c == 'en') return en;
  final t = _t[c]?[en];
  return (t == null || t.isEmpty) ? en : t;
}

bool isArabic(BuildContext context) => _code(context) == 'ar';

/// First launch: the user picks the app language once. Saved in SharedPreferences.
class LanguagePickerScreen extends StatelessWidget {
  const LanguagePickerScreen({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(
        body: SafeArea(
          child: ListView(
            padding: const EdgeInsets.all(24),
            children: [
              const SizedBox(height: 24),
              const Icon(Icons.language, size: 56),
              const SizedBox(height: 16),
              const Text('اختر اللغة / Choose language', textAlign: TextAlign.center, style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
              const SizedBox(height: 24),
              for (final e in kLangs.entries)
                Card(
                  child: ListTile(
                    title: Text(e.value, style: const TextStyle(fontSize: 18)),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => Lang.set(e.key),
                  ),
                ),
            ],
          ),
        ),
      );
}

/// A small button on every screen to change the language later.
class LanguageButton extends StatelessWidget {
  const LanguageButton({super.key});

  @override
  Widget build(BuildContext context) => PositionedDirectional(
        bottom: MediaQuery.of(context).padding.bottom + 8,
        start: 8,
        child: Opacity(
          opacity: 0.7,
          child: Material(
            type: MaterialType.circle,
            color: Theme.of(context).colorScheme.primaryContainer,
            child: IconButton(
            icon: const Icon(Icons.language, size: 20),
            onPressed: () => showDialog<void>(
              context: appNavKey.currentContext!,
              builder: (c) => SimpleDialog(
                children: [
                  for (final e in kLangs.entries)
                    SimpleDialogOption(
                      onPressed: () {
                        Lang.set(e.key);
                        Navigator.of(c).pop();
                      },
                      child: Text(e.value),
                    ),
                ],
              ),
            ),
            ),
          ),
        ),
      );
}
"""


def _dart_str(t: str) -> str:
    return "'" + re.sub(r"([\\$'])", r"\\\1", t.replace("\n", " ")) + "'"


def gen_l10n(table: dict[str, dict[str, str]] | None = None) -> str:
    table = table or {}
    langs = ", ".join(f"'{k}': {_dart_str(v)}" for k, v in LANGS.items())
    rows = []
    for lang in EXTRA_LANGS:
        pairs = ", ".join(f"{_dart_str(en)}: {_dart_str(tx)}" for en, tx in table.get(lang, {}).items())
        rows.append(f"'{lang}': {{{pairs}}}")
    return L10N.replace("@@LANGS@@", langs).replace("@@TABLE@@", ", ".join(rows))


_TR_RE = re.compile(r"tr\(\s*context\s*,\s*'((?:\\.|[^'\\\n])*)'\s*,\s*'((?:\\.|[^'\\\n])*)'\s*\)")


def extract_strings(files: dict[str, str]) -> list[str]:
    """Every English text passed to tr(context, 'English', 'Arabic') in the screens, in order, no duplicates."""
    seen: dict[str, None] = {}
    for path, src in files.items():
        if path.startswith("lib/screens/"):
            for en, _ar in _TR_RE.findall(src):
                seen.setdefault(en.replace("\\'", "'").replace("\\\\", "\\"), None)
    return list(seen)


_TRANSLATE = """Translate these short app UI texts from English into French (fr), Spanish (es) and Turkish (tr).
Keep each translation short, natural for a mobile app, same meaning. Keep placeholders like $name or {{0}} unchanged.
Answer with JSON only: an object whose keys are the numbers below and whose values are objects {{"fr": "...", "es": "...", "tr": "..."}}.
Texts:
{items}"""


def translate_strings(router: ProviderRouter, plan: dict, strings: list[str]) -> dict[str, dict[str, str]]:
    """One extra provider call (chunks of 60 texts). Anything missing or malformed is simply left out and the app
    shows English for it. Never raises: translation must not fail a build."""
    table: dict[str, dict[str, str]] = {l: {} for l in EXTRA_LANGS}
    for start in range(0, len(strings), 60):
        chunk = strings[start:start + 60]
        items = "\n".join(f"{i}: {t}" for i, t in enumerate(chunk))
        try:
            resp = router.generate(ProviderRequest(manager="development", idea_text=f"{plan['name']}: UI translation"[:900],
                                                   instruction=_TRANSLATE.format(items=items), max_output_tokens=6000))
            m = re.search(r"\{.*\}", resp.text, re.S)
            data = json.loads(m.group(0)) if m else {}
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        for k, v in data.items():
            if not (isinstance(v, dict) and str(k).isdigit() and int(k) < len(chunk)):
                continue
            for lang in EXTRA_LANGS:
                tx = v.get(lang)
                if isinstance(tx, str) and 0 < len(tx) <= 300:
                    table[lang][chunk[int(k)]] = tx.strip()
    return table


def refresh_l10n(router: ProviderRouter, plan: dict, files: dict[str, str]) -> int:
    """(Re)build lib/l10n.dart from the screens as they are now. Returns how many texts were collected."""
    strings = extract_strings(files)
    files["lib/l10n.dart"] = gen_l10n(translate_strings(router, plan, strings) if strings else {})
    return len(strings)


def gen_theme(name: str) -> str:
    """A small fixed design system (colour scheme, shape and spacing), light and
    dark. Only long-stable Flutter theme APIs are used so the project compiles
    on any current stable SDK."""
    seed = f"0x{seed_color(name):08X}"
    return f"""import 'package:flutter/material.dart';

const Color kSeed = Color({seed});

ThemeData _build(Brightness brightness) {{
  final scheme = ColorScheme.fromSeed(seedColor: kSeed, brightness: brightness);
  final shape = RoundedRectangleBorder(borderRadius: BorderRadius.circular(14));
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: scheme.surface,
    visualDensity: VisualDensity.standard,
    appBarTheme: AppBarTheme(
      centerTitle: true,
      backgroundColor: scheme.surface,
      foregroundColor: scheme.onSurface,
      elevation: 0,
      scrolledUnderElevation: 0,
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(64, 48),
        shape: shape,
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(64, 48),
        shape: shape,
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
      ),
    ),
    floatingActionButtonTheme: FloatingActionButtonThemeData(
      backgroundColor: scheme.primary,
      foregroundColor: scheme.onPrimary,
      shape: shape,
    ),
    snackBarTheme: SnackBarThemeData(behavior: SnackBarBehavior.floating, shape: shape),
  );
}}

ThemeData lightTheme() => _build(Brightness.light);
ThemeData darkTheme() => _build(Brightness.dark);
"""


def gen_main(pkg: str, plan: dict) -> str:
    screens = plan["screens"]
    imports = "\n".join(f"import 'screens/{s['id']}_screen.dart';" for s in screens)
    routes = ",\n".join(f"        '/{s['id']}': (_) => const {pascal(s['id'])}Screen()" for s in screens)
    title = plan["name"].replace("'", "").replace("$", "")
    return f"""import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'l10n.dart';
import 'theme.dart';
{imports}

void main() => runApp(const GeneratedApp());

class GeneratedApp extends StatefulWidget {{
  const GeneratedApp({{super.key}});

  @override
  State<GeneratedApp> createState() => _GeneratedAppState();
}}

class _GeneratedAppState extends State<GeneratedApp> {{
  bool _ready = false;

  @override
  void initState() {{
    super.initState();
    Lang.load().whenComplete(() {{
      if (mounted) setState(() => _ready = true);
    }});
  }}

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<String?>(
        valueListenable: Lang.current,
        builder: (context, code, _) => MaterialApp(
          title: '{title}',
          navigatorKey: appNavKey,
          theme: lightTheme(),
          darkTheme: darkTheme(),
          themeMode: ThemeMode.system,
          locale: code == null ? null : Locale(code),
          supportedLocales: [for (final c in kLangs.keys) Locale(c)],
          localizationsDelegates: const [
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          home: !_ready
              ? const Scaffold(body: Center(child: CircularProgressIndicator()))
              : (code == null ? const LanguagePickerScreen() : const {pascal(screens[0]['id'])}Screen()),
          routes: {{
{routes},
          }},
          builder: (context, child) => Stack(
            children: [
              child ?? const SizedBox.shrink(),
              if (code != null) const LanguageButton(),
            ],
          ),
        ),
      );
}}
"""


def gen_pubspec(pkg: str, plan: dict) -> str:
    # flutter_localizations pins intl to the SDK's own version, so intl must not carry a range of its own.
    deps = "\n".join(f"  {d}: {'any' if d == 'intl' else DEP_VERSIONS[d]}" for d in plan["architecture"]["dependencies"])
    return f"""name: {pkg}
description: {plan['name'].replace(':', ' ')} (generated by Octavera)
publish_to: none
version: 0.1.0+1
environment:
  sdk: ">=3.3.0 <4.0.0"
dependencies:
  flutter:
    sdk: flutter
  flutter_localizations:
    sdk: flutter
{deps}
dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^4.0.0
flutter:
  uses-material-design: true
"""


def gen_test(pkg: str, plan: dict) -> str:
    return f"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:{pkg}/main.dart';

void main() {{
  testWidgets('app starts on the home screen', (tester) async {{
    SharedPreferences.setMockInitialValues({{}});
    await tester.pumpWidget(const GeneratedApp());
    await tester.pumpAndSettle();
    expect(find.byType(Scaffold), findsWidgets);
  }});
}}
"""


_SAMPLE = {"String": "'sample'", "int": "7", "double": "1.5", "bool": "true", "DateTime": "DateTime.utc(2024, 1, 2, 3, 4, 5)"}


def gen_model_tests(pkg: str, plan: dict) -> str:
    """Deterministic unit tests for every data model: JSON round trip, field
    values kept, and a second round trip stays identical."""
    models = plan["architecture"]["data_models"]
    imports = "\n".join(f"import 'package:{pkg}/models/{camel_file(m['name'])}.dart';" for m in models)
    body = []
    for m in models:
        args = ", ".join(f"{f['name']}: {_SAMPLE[f['type']]}" for f in m["fields"])
        first = m["fields"][0]
        body.append(f"""  test('{m['name']} survives a JSON round trip', () {{
    final a = {m['name']}({args});
    final b = {m['name']}.fromJson(jsonDecode(jsonEncode(a.toJson())) as Map<String, dynamic>);
    expect(b.toJson(), a.toJson());
    expect(b.{first['name']}, a.{first['name']});
    expect(jsonEncode(b.toJson()), jsonEncode({m['name']}.fromJson(b.toJson()).toJson()));
  }});""")
    return "import 'dart:convert';\n\nimport 'package:flutter_test/flutter_test.dart';\n" + imports + "\n\nvoid main() {\n" + "\n\n".join(body) + "\n}\n"


# ----------------------------- AI-written screens --------------------------

# ---- Batch 4: allowed widgets and screen templates --------------------------
# A generated screen may call only these classes (plus classes it declares itself,
# the plan's model classes and the AppStore). Anything else is rejected with its
# name, and the model is asked again. The list is deliberately wide: it blocks
# invented widgets, not normal Material 3 layout.
ALLOWED_CLASSES = frozenset("""
Scaffold AppBar SafeArea Column Row Stack Positioned PositionedDirectional Expanded Flexible Spacer Center Align
Padding SizedBox Container DecoratedBox ConstrainedBox FractionallySizedBox AspectRatio Wrap
ListView GridView SingleChildScrollView CustomScrollView SliverList SliverToBoxAdapter SliverAppBar SliverPadding
Card ListTile ExpansionTile Divider Chip ChoiceChip FilterChip InputChip ActionChip CircleAvatar Icon Image
Text RichText TextSpan SelectableText TextField TextFormField Form DropdownButton DropdownMenuItem DropdownButtonFormField
SegmentedButton ButtonSegment Switch SwitchListTile Checkbox CheckboxListTile Radio RadioListTile Slider RangeSlider
ElevatedButton FilledButton FilledButton OutlinedButton TextButton IconButton FloatingActionButton
SnackBar AlertDialog SimpleDialog BottomSheet NavigationBar NavigationDestination NavigationRail BottomNavigationBar
BottomNavigationBarItem TabBar Tab TabBarView DefaultTabController Drawer DrawerHeader PopupMenuButton PopupMenuItem
CircularProgressIndicator LinearProgressIndicator RefreshIndicator Tooltip Dismissible Draggable DragTarget
GestureDetector InkWell Ink Material Opacity AnimatedContainer AnimatedOpacity AnimatedSwitcher AnimatedSize
FadeTransition ScaleTransition SlideTransition Hero Visibility Offstage IgnorePointer AbsorbPointer
LayoutBuilder MediaQuery Builder StatefulBuilder FutureBuilder StreamBuilder ValueListenableBuilder
Theme ThemeData ColorScheme TextStyle BoxDecoration BoxShadow BorderRadius BorderRadiusDirectional Radius Border
BorderSide RoundedRectangleBorder StadiumBorder CircleBorder OutlineInputBorder InputDecoration EdgeInsets
EdgeInsetsDirectional Alignment AlignmentDirectional Offset Size Rect Color Colors Icons Curves Duration DateTime
TimeOfDay DateTimeRange TextEditingController ScrollController FocusNode GlobalKey ValueNotifier
Navigator MaterialPageRoute ScaffoldMessenger Timer Random Future Stream Completer Map List Set String int double
num bool Object Exception Error StateError ArgumentError FormatException RegExp Uri Duration Stopwatch
JsonEncoder JsonDecoder LinearGradient RadialGradient Transform Matrix4 FittedBox ClipRRect ClipOval
CustomPaint CustomPainter Canvas Paint Path TextAlign FontWeight Key State StatefulWidget StatelessWidget Widget
BuildContext VoidCallback AppStore DateFormat NumberFormat Uuid MainAxisAlignment CrossAxisAlignment
Function Directionality ColoredBox SnackBarAction AlwaysScrollableScrollPhysics BouncingScrollPhysics ClampingScrollPhysics
NeverScrollableScrollPhysics IntrinsicHeight IntrinsicWidth BoxConstraints SliverChildBuilderDelegate SliverChildListDelegate
SliverGridDelegateWithFixedCrossAxisCount SliverGridDelegateWithMaxCrossAxisExtent TextInputType TextInputAction
FilteringTextInputFormatter LengthLimitingTextInputFormatter PageView PageController Scrollbar SliverFillRemaining Semantics
MergeSemantics ExcludeSemantics VerticalDivider ButtonStyle SearchBar Badge SweepGradient ShaderMask BackdropFilter
WidgetStateProperty MaterialStateProperty TweenAnimationBuilder Tween AnimationController CurvedAnimation Animation
StrutStyle LimitedBox UnconstrainedBox OverflowBox Baseline Table TableRow TableCell DataTable DataColumn DataRow DataCell
Stepper Step ReorderableListView KeyedSubtree ValueKey ObjectKey UniqueKey PageStorageKey EdgeInsetsGeometry TextDirection
ImageIcon IconData RotatedBox RotationTransition AnimatedBuilder AnimatedPositioned AnimatedCrossFade AnimatedDefaultTextStyle
AnimatedList Listener NotificationListener Focus FocusScope PopScope ListBody Locale TextEditingValue TextSelection
Clipboard ClipboardData HapticFeedback SystemMouseCursors MouseRegion ThemeMode Placeholder
""".split())

_CALL_RE = re.compile(r"(?<![\w.$])(?:const\s+|new\s+)?([A-Z][A-Za-z0-9_]*)\s*(?:<[^>()]*>)?\s*\(")
_DECL_RE = re.compile(r"\b(?:class|enum|mixin|typedef|extension)\s+([A-Z][A-Za-z0-9_]*)")


def disallowed_classes(code: str, model_names: set[str]) -> list[str]:
    """Class names called in the code that are neither allowed, declared in the file nor plan models."""
    bare = _strip_dart_literals(code)
    declared = set(_DECL_RE.findall(bare))
    called = set(_CALL_RE.findall(bare))
    return sorted(c for c in called if c not in ALLOWED_CLASSES and c not in declared and c not in model_names)


SCREEN_TEMPLATES = {
    "list": ("a list of saved items", "Scaffold(appBar, body: loading ? Center(CircularProgressIndicator) : items.isEmpty ? empty state (Icon + Text) : "
             "ListView.separated of Card/ListTile with Dismissible or trailing delete IconButton, floatingActionButton to add)"),
    "form": ("a form that creates or edits one item", "Scaffold(appBar, body: Form(ListView of TextFormField/DropdownButtonFormField/Switch, "
             "validator on each required field, FilledButton Save that calls AppStore.saveAll then Navigator.pop))"),
    "detail": ("one item with its details and actions", "Scaffold(appBar, body: ListView of Card sections with label/value rows, "
               "OutlinedButton for secondary actions, FilledButton for the main action)"),
    "dashboard": ("a summary of numbers and recent items", "Scaffold(appBar, body: ListView: Wrap of stat Cards (big number + label), "
                  "then a recent-items list, and an empty state when there is no data)"),
    "tracker": ("a daily tracker with a counter, a timer or a check-off", "Scaffold(appBar, body: Column: big current value, "
                "row of FilledButton actions, then today's entries list; persist each action through AppStore)"),
    "settings": ("simple settings", "Scaffold(appBar, body: ListView of SwitchListTile/ListTile rows saved through AppStore)"),
}


def pick_template(screen: dict) -> str:
    text = " ".join([screen.get("id", ""), screen.get("name", ""), screen.get("purpose", ""), " ".join(screen.get("elements", []))]).lower()
    order = (("settings", ("setting", "preference")), ("form", ("form", "add ", "create", "edit", "input", "new ")),
             ("dashboard", ("dashboard", "summary", "overview", "stats", "home")),
             ("tracker", ("track", "counter", "timer", "streak", "log")),
             ("detail", ("detail", "view ", "profile")), ("list", ("list", "history", "items", "all ")))
    for key, words in order:
        if any(w in text for w in words):
            return key
    return "list"


def template_text(screen: dict) -> str:
    key = pick_template(screen)
    what, skeleton = SCREEN_TEMPLATES[key]
    return (f"Start from the '{key}' layout ({what}): {skeleton}. This is a layout shape to follow, not code to copy; "
            "keep it complete and working.")


_SCREEN_INSTR = """You are the Development Director. Write ONE complete Flutter (Dart 3, Material 3) screen file.
Class: `class {cls} extends StatefulWidget` with `const {cls}({{super.key}});`. It must be a working screen, not a placeholder:
real state with setState, real input handling, real persistence through the store below.
Screen: {name} - {purpose}. Elements: {elements}.
Navigate only with Navigator.pushNamed(context, '/<id>') to these routes: {nav}.
Storage API (import 'package:{pkg}/store.dart'): AppStore.instance.list(String model) -> Future<List<Map<String,dynamic>>>;
AppStore.instance.saveAll(String model, List<Map<String,dynamic>> items). Models and fields: {models}.
Model classes already exist in package:{pkg}/models/<file>.dart: const constructor with named required fields of EXACTLY the listed types
(a DateTime field takes a DateTime value, never a String), plus toJson() -> Map and a Model.fromJson(Map) factory. Nothing else exists:
never call toMap, copyWith, fromMap or any other method. Save with item.toJson(); read with Model.fromJson(map).
Each item map has an 'id' (String) you create yourself from DateTime.now().microsecondsSinceEpoch.toString().
Allowed imports only: package:flutter/material.dart, dart:async (Timer for timers), dart:convert, dart:math, package:{pkg}/store.dart, package:{pkg}/l10n.dart, package:{pkg}/models/<file>.dart{extra}.
Forbidden: network, files, directories, platform channels, URLs, API keys (use only AppStore for data; export by showing text in a dialog).
{template}
Use only these widget and helper classes: {allowed}. Any other class name is rejected.
Import only what you actually use (unused imports are errors in review). Handle empty and loading states.
Every AppStore call (list or saveAll) must be inside try {{ }} catch (_) {{ }} finally {{ }}; the finally block sets the loading flag to false (inside setState, only if mounted), so a spinner can never stay forever.
{bilingual}
Answer with the Dart source only, no markdown fences, no explanation."""


BILINGUAL_RULES = (
    "The app supports Arabic and English (a later step translates the English into French, Spanish and Turkish, so keep each English text short, complete and free of $ interpolation; build sentences with + or separate tr calls). Add import 'package:{pkg}/l10n.dart'; and write EVERY user-visible string "
    "as tr(context, 'English text', 'النص العربي'), with a natural Arabic version. Never use tr(...) inside a const expression "
    "(write Text(tr(context, ...)) without const on that widget). Layout must work right-to-left: use EdgeInsetsDirectional and "
    "AlignmentDirectional, never hard-coded left or right. Design: take every colour from Theme.of(context).colorScheme and every "
    "text style from Theme.of(context).textTheme (no Colors.xxx for surfaces or text), use Card or rounded containers with 16 "
    "radius, 16 to 24 spacing, and an empty state with an icon and a short sentence."
)

_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


def _strip_dart_literals(code: str) -> str:
    """Remove comments and string literals so brackets inside text (for example a ':)' label) are not counted."""
    code = re.sub(r"//[^\n]*", "", code)
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    code = re.sub(r"'''.*?'''|\"\"\".*?\"\"\"", "''", code, flags=re.S)
    code = re.sub(r"'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"", "''", code)
    return code


def validate_screen(src: str, cls: str, pkg: str, deps: list[str], bilingual: bool = False,
                    model_names: set[str] | None = None) -> str:
    code = src.strip()
    code = re.sub(r"^```(?:dart)?\s*", "", code)
    code = re.sub(r"\s*```$", "", code).strip()
    if not (200 <= len(code) <= 30000):
        raise GenerationError("screen size out of range")
    if not re.search(rf"class\s+{cls}\s+extends\s+StatefulWidget", code) or not re.search(rf"const\s+{cls}\(\{{\s*super\.key\s*\}}\)", code):
        raise GenerationError(f"class {cls} with const constructor missing")
    for tok in FORBIDDEN:
        if tok in code:
            raise GenerationError(f"forbidden token: {tok}")
    if _DIO_RE.search(code):
        raise GenerationError("forbidden token: dio")
    allowed = {"package:flutter/material.dart", "dart:async", "dart:convert", "dart:math", f"package:{pkg}/store.dart", f"package:{pkg}/l10n.dart"}
    allowed |= {f"package:{d}/{d}.dart" for d in deps if d != "shared_preferences"}
    for imp in re.findall(r"import\s+['\"]([^'\"]+)['\"]", code):
        if imp not in allowed and not imp.startswith(f"package:{pkg}/models/"):
            raise GenerationError(f"import not allowed: {imp}")
    if re.search(r"\b(File|Directory|Process|Socket|HttpClient)\s*\(", code):
        raise GenerationError("file, process or network classes are not allowed")
    if bilingual:
        if f"package:{pkg}/l10n.dart" not in code or "tr(context" not in code:
            raise GenerationError("bilingual: use tr(context, 'English', 'Arabic') from l10n.dart for every visible string")
        if not _ARABIC_RE.search(code):
            raise GenerationError("bilingual: Arabic strings are missing")
    bare = _strip_dart_literals(code)
    if "AppStore" in bare and not (re.search(r"\btry\b", bare) and re.search(r"\bcatch\b", bare) and re.search(r"\bfinally\b", bare)):
        raise GenerationError("every load from AppStore must be inside try { } catch (_) { } finally { } and the finally block must clear the loading flag")
    if model_names is not None:
        bad = disallowed_classes(code, model_names)
        if bad:
            raise GenerationError("these classes are not in the allowed list: " + ", ".join(bad[:8]))
    for a, b in ("()", "{}", "[]"):
        if bare.count(a) != bare.count(b):
            raise GenerationError(f"unbalanced {a}{b}")
    return code + "\n"


def gen_screen(router: ProviderRouter, plan: dict, screen: dict, pkg: str) -> str:
    cls = pascal(screen["id"]) + "Screen"
    deps = plan["architecture"]["dependencies"]
    models = "; ".join(f"{m['name']}({', '.join(f['name'] + ':' + f['type'] for f in m['fields'])})" for m in plan["architecture"]["data_models"])
    extra = "".join(f", package:{d}/{d}.dart" for d in deps if d != "shared_preferences")
    instr = _SCREEN_INSTR.format(cls=cls, name=screen["name"], purpose=screen["purpose"], elements="; ".join(screen["elements"]),
                                 nav=", ".join(screen["navigates_to"]) or "none", pkg=pkg, models=models, extra=extra,
                                 bilingual=BILINGUAL_RULES.format(pkg=pkg), template=template_text(screen),
                                 allowed=" ".join(sorted(ALLOWED_CLASSES)))
    err: Exception | None = None
    last_text = ""
    for _ in range(3):
        try:
            resp = router.generate(ProviderRequest(manager="development", idea_text=f"{plan['name']}: {plan['prd']['summary']}"[:900],
                                                   instruction=instr, max_output_tokens=6000))
            last_text = resp.text
            return validate_screen(resp.text, cls, pkg, deps, bilingual=True,
                                   model_names={m["name"] for m in plan["architecture"]["data_models"]})
        except (GenerationError, ProviderError, AllProvidersUnavailable) as e:
            err = e
            if last_text:
                import sys
                print(f"::group::rejected {screen['id']} ({e})\n{last_text}\n::endgroup::", file=sys.stderr)
                last_text = ""
            instr += f"\nYour previous answer was rejected ({e}). Fix it. Dart source only."
    raise GenerationError(f"screen {screen['id']}: {err}")


def generate_project(router: ProviderRouter, plan: dict) -> dict[str, str]:
    """Return {relative path: file text} for the whole project."""
    if plan.get("category") == "game":
        from .gamegen import generate_game_project
        return generate_game_project(router, plan)
    pkg = snake(plan["name"])
    files: dict[str, str] = {
        "pubspec.yaml": gen_pubspec(pkg, plan),
        "analysis_options.yaml": "include: package:flutter_lints/flutter.yaml\n",
        "lib/main.dart": gen_main(pkg, plan),
        "lib/store.dart": gen_store(plan),
        "lib/l10n.dart": gen_l10n(),
        "lib/theme.dart": gen_theme(plan["name"]),
        "test/widget_test.dart": gen_test(pkg, plan),
        "test/models_test.dart": gen_model_tests(pkg, plan),
        ".gitignore": ".dart_tool/\nbuild/\n.flutter-plugins*\n",
    }
    for m in plan["architecture"]["data_models"]:
        files[f"lib/models/{camel_file(m['name'])}.dart"] = gen_model(m)
    for s in plan["screens"]:
        files[f"lib/screens/{s['id']}_screen.dart"] = gen_screen(router, plan, s, pkg)
    refresh_l10n(router, plan, files)
    return files


# ----------------------------- analyzer repair loop ------------------------

_ERR = re.compile(r"^\s*error\s+\u2022\s+(.*?)\s+\u2022\s+(lib/[^:\s]+):(\d+):(\d+)", re.M)


def parse_analyzer_errors(text: str) -> dict[str, list[str]]:
    """flutter analyze output -> {file: ["line N: message", ...]} (errors only)."""
    out: dict[str, list[str]] = {}
    for msg, path, line, _ in _ERR.findall(text):
        out.setdefault(path, []).append(f"line {line}: {msg}")
    return out


_REPAIR = """You are the Development Director. This Flutter screen file failed `flutter analyze`.
Fix ONLY these errors and keep the behaviour. Same class and constructor.
Model classes already exist in package:{pkg}/models/<file>.dart: const constructor with named required fields of EXACTLY the listed types
(a DateTime field takes a DateTime value, never a String), plus toJson() -> Map and a Model.fromJson(Map) factory. Nothing else exists:
never call toMap, copyWith, fromMap or any other method. Save with item.toJson(); read with Model.fromJson(map).
Models and fields: {models}. No dart:io, no File or Directory.
Allowed imports only: package:flutter/material.dart, dart:async (Timer for timers), dart:convert, dart:math, package:{pkg}/store.dart, package:{pkg}/l10n.dart, package:{pkg}/models/<file>.dart{extra}.
{bilingual}
Import only what you use. Answer with the full corrected Dart source only, no markdown.
Errors:
{errors}
Current source:
{src}"""


def _merge(a: dict[str, list[str]], b: dict[str, list[str]] | None) -> dict[str, list[str]]:
    out = {k: list(v) for k, v in a.items()}
    for k, v in (b or {}).items():
        out.setdefault(k, []).extend(v)
    return out


def repair_files(router: ProviderRouter, plan: dict, files: dict[str, str], analyzer_text: str,
                 extra_errors: dict[str, list[str]] | None = None) -> list[str]:
    """One repair round. Rewrites each screen file that has analyzer errors and
    passes the corrected source through the same validator. Returns the paths
    it changed. A file whose repair is rejected is left unchanged (and will
    show up as an error again in the next analysis)."""
    if plan.get("category") == "game":
        from .gamegen import repair_game_files
        return repair_game_files(router, plan, files, analyzer_text, extra_errors)
    pkg = snake(plan["name"])
    deps = plan["architecture"]["dependencies"]
    extra = "".join(f", package:{d}/{d}.dart" for d in deps if d != "shared_preferences")
    models_txt = "; ".join(f"{m['name']}({', '.join(f['name'] + ':' + f['type'] for f in m['fields'])})" for m in plan["architecture"]["data_models"])
    changed = []
    for path, errs in _merge(parse_analyzer_errors(analyzer_text), extra_errors).items():
        if path not in files or not path.startswith("lib/screens/"):
            continue
        cls = pascal(path.split("/")[-1].removesuffix("_screen.dart")) + "Screen"
        instr = _REPAIR.format(pkg=pkg, extra=extra, models=models_txt, errors="\n".join(errs[:15]), src=files[path], bilingual=BILINGUAL_RULES.format(pkg=pkg))
        rejected = ""
        for _try in range(2):  # a rejected rewrite is re-asked once with the exact validator message
            try:
                resp = router.generate(ProviderRequest(manager="development", idea_text=f"{plan['name']}: repair {path}"[:900],
                                                       instruction=instr + rejected, max_output_tokens=6000))
                files[path] = validate_screen(resp.text, cls, pkg, deps, bilingual=True)
                changed.append(path)
                break
            except GenerationError as e:
                rejected = f"\nYour previous rewrite was rejected ({str(e)[:300]}). Fix it. Dart source only."
            except (ProviderError, AllProvidersUnavailable):
                break
    if changed:
        refresh_l10n(router, plan, files)
    return changed
