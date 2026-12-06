"""Milestone 4, steps 5-6 (plan sec. 8): generate a real Flutter project from
an approved plan. CODE writes the scaffold, models, local store, routes and a
smoke test, so those parts are deterministic and consistent with the plan.
The Development Director (a real provider call) writes one screen file per
planned screen; each file is validated before it is accepted. Whether the
whole project compiles is decided by `flutter analyze` and `flutter test`
(run by the workflow), never assumed here."""
from __future__ import annotations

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
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if not s or not s[0].isalpha():
        s = "app_" + s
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

/// Local-only storage: each model is a JSON list under its own key.
class AppStore {
  AppStore._();
  static final AppStore instance = AppStore._();

  Future<List<Map<String, dynamic>>> list(String model) async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getString(model);
    if (raw == null) return [];
    return (jsonDecode(raw) as List).cast<Map<String, dynamic>>();
  }

  Future<void> saveAll(String model, List<Map<String, dynamic>> items) async {
    final p = await SharedPreferences.getInstance();
    await p.setString(model, jsonEncode(items));
  }
}
"""


_SEEDS = (0xFF0E7C86, 0xFF5B5BD6, 0xFF2E7D5B, 0xFFB5552B, 0xFF8E4585, 0xFF2F6DB5)


def seed_color(name: str) -> int:
    """Stable brand colour for an app, chosen from a fixed palette by its name."""
    return _SEEDS[sum(ord(c) for c in name) % len(_SEEDS)]


L10N = """import 'package:flutter/widgets.dart';

/// Bilingual text: the Arabic string on an Arabic device, English otherwise.
/// Layout direction follows the locale automatically.
String tr(BuildContext context, String en, String ar) =>
    Localizations.localeOf(context).languageCode == 'ar' ? ar : en;

bool isArabic(BuildContext context) => Localizations.localeOf(context).languageCode == 'ar';
"""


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

import 'theme.dart';
{imports}

void main() => runApp(const GeneratedApp());

class GeneratedApp extends StatelessWidget {{
  const GeneratedApp({{super.key}});

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: '{title}',
        theme: lightTheme(),
        darkTheme: darkTheme(),
        themeMode: ThemeMode.system,
        supportedLocales: const [Locale('en'), Locale('ar')],
        localizationsDelegates: const [
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        initialRoute: '/{screens[0]['id']}',
        routes: {{
{routes},
        }},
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
Import only what you actually use (unused imports are errors in review). Handle empty and loading states.
{bilingual}
Answer with the Dart source only, no markdown fences, no explanation."""


BILINGUAL_RULES = (
    "The app is bilingual (Arabic and English). Add import 'package:{pkg}/l10n.dart'; and write EVERY user-visible string "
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


def validate_screen(src: str, cls: str, pkg: str, deps: list[str], bilingual: bool = False) -> str:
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
                                 bilingual=BILINGUAL_RULES.format(pkg=pkg))
    err: Exception | None = None
    last_text = ""
    for _ in range(3):
        try:
            resp = router.generate(ProviderRequest(manager="development", idea_text=f"{plan['name']}: {plan['prd']['summary']}"[:900],
                                                   instruction=instr, max_output_tokens=6000))
            last_text = resp.text
            return validate_screen(resp.text, cls, pkg, deps, bilingual=True)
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
        "lib/store.dart": STORE,
        "lib/l10n.dart": L10N,
        "lib/theme.dart": gen_theme(plan["name"]),
        "test/widget_test.dart": gen_test(pkg, plan),
        "test/models_test.dart": gen_model_tests(pkg, plan),
        ".gitignore": ".dart_tool/\nbuild/\n.flutter-plugins*\n",
    }
    for m in plan["architecture"]["data_models"]:
        files[f"lib/models/{camel_file(m['name'])}.dart"] = gen_model(m)
    for s in plan["screens"]:
        files[f"lib/screens/{s['id']}_screen.dart"] = gen_screen(router, plan, s, pkg)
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
        try:
            resp = router.generate(ProviderRequest(manager="development", idea_text=f"{plan['name']}: repair {path}"[:900],
                                                   instruction=instr, max_output_tokens=6000))
            files[path] = validate_screen(resp.text, cls, pkg, deps, bilingual=True)
            changed.append(path)
        except (GenerationError, ProviderError, AllProvidersUnavailable):
            continue
    return changed
