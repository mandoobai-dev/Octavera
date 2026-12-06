import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:octavera/data/sample_data.dart';
import 'package:octavera/data/scoring.dart' as scoring;
import 'package:octavera/main.dart';
import 'package:octavera/services/backend_builds.dart' show ProviderKeys, backendScreensLive, urlOpener;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:octavera/screens/apps_screen.dart';
import 'package:octavera/screens/research_screen.dart';
import 'package:octavera/screens/score_detail_screen.dart';
import 'package:octavera/screens/system_screens.dart';
import 'package:octavera/widgets/manager_card.dart';

import 'start_build_test.dart' show testApp;

void setLocale(String code) => localeNotifier.value = Locale(code);

/// ListViews build lazily; give tests a tall surface so every section exists.
void tallSurface(WidgetTester tester) {
  tester.view.physicalSize = const Size(1200, 3200);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

/// Scoring fixtures: the exact ratings/evidence the retired sample ideas
/// carried (kept here so the scoring port stays tested against known values;
/// the app itself ships no sample ideas any more).
const waterRatings = <String, List<double>>{
  'problem_importance': [8, 9, 8, 7, 9, 8, 8],
  'audience_potential': [7, 8, 7, 7, 8, 7, 6],
  'differentiation': [6, 7, 5, 6, 7, 6, 6],
  'monetization': [5, 6, 6, 5, 7, 6, 5],
  'development_simplicity': [9, 8, 9, 9, 8, 9, 8],
  'free_feasibility': [9, 9, 8, 9, 8, 8, 9],
  'viral_potential': [5, 6, 4, 6, 5, 5, 7],
  'scalability': [7, 7, 8, 6, 7, 8, 7],
};

const waterEvidence = <String, double>{
  'problem_importance': 0.8,
  'audience_potential': 0.4,
  'differentiation': 1.0,
  'monetization': 0.0,
  'development_simplicity': 0.8,
  'free_feasibility': 0.8,
  'viral_potential': 0.0,
  'scalability': 0.4,
};

const focusTimerRatings = <String, List<double>>{
  'problem_importance': [6, 5, 7, 6, 6, 4, 6],
  'audience_potential': [6, 7, 5, 6, 6, 8, 6],
  'differentiation': [5, 6, 4, 5, 3, 5, 6],
  'monetization': [5, 4, 6, 5, 5, 3, 5],
  'development_simplicity': [7, 8, 6, 7, 7, 9, 7],
  'free_feasibility': [7, 6, 8, 7, 5, 7, 7],
  'viral_potential': [6, 5, 7, 6, 6, 4, 6],
  'scalability': [5, 6, 4, 5, 6, 3, 5],
};

SampleIdea waterIdea() => const SampleIdea(
      nameEn: 'Water Reminder',
      nameAr: 'تذكير شرب الماء',
      descEn: 'Offline water tracker with smart reminders and a home-screen widget.',
      descAr: 'متتبع لشرب الماء يعمل دون إنترنت مع تذكيرات ذكية وودجت للشاشة الرئيسية.',
      ratings: waterRatings,
      evidenceStrength: waterEvidence,
      votes: {
        'innovation': true,
        'market_research': true,
        'business': false,
        'cto': true,
        'creative': true,
        'development': true,
        'qa_security': true,
      },
      strengthsEn: ['Clear daily use case', 'Works fully offline'],
      strengthsAr: ['حالة استخدام يومية واضحة', 'يعمل دون اتصال بالكامل'],
      weaknessesEn: ['Crowded category', 'Weak monetization'],
      weaknessesAr: ['فئة مزدحمة بالمنافسين', 'ربحية ضعيفة'],
      risksEn: ['Many free competitors', 'Low switching cost'],
      risksAr: ['منافسون مجانيون كثر', 'تكلفة انتقال منخفضة'],
    );

/// Saved-runs payload for the Apps screen's injected-payload tests (the app
/// itself no longer ships it; kept so the downloads details/delete logic
/// stays covered).
const appsPayload = r'''
{
  "source": "saved real build runs (GitHub Actions)",
  "apps": [
    {
      "name": "MicroHabit Loop",
      "package": "com.octavera.generated.microhabit_loop",
      "version": "0.1.0",
      "status": "built",
      "tag": "utility",
      "idea": "A minimalist habit tracker designed around ultra-short, stackable micro-actions that eliminate friction and decision fatigue. It uses a local-first architecture to help users build consistency through tiny daily repetitions without cloud dependencies or notification spam."
    },
    {
      "name": "Dodge Drift",
      "package": "com.octavera.generated.dodge_drift",
      "version": "0.1.0",
      "status": "built",
      "tag": "game",
      "idea": "A one-finger arcade game where you slide a small ship left and right to dodge falling rocks that speed up over time. Short rounds, local high score, works offline."
    },
    {
      "name": "Split Quick",
      "package": "com.octavera.generated.split_quick",
      "version": "0.1.0",
      "status": "built",
      "tag": "utility",
      "idea": "A tiny offline bill splitter. Enter the total, tip percent and number of people and see each person's share at once. Saves recent splits on the device."
    },
    {
      "name": "Focus Sprints",
      "package": "com.octavera.generated.focus_sprints",
      "version": "0.1.1",
      "status": "built",
      "tag": "productivity",
      "idea": "An offline focus timer with short work sprints and breaks plus a simple task list for the day. Counts finished sprints per task and keeps a daily total on the device."
    }
  ],
  "versions": [
    {
      "app": "Focus Sprints",
      "version": "0.1.1",
      "parent": "0.1.0",
      "note": "improved by Octavera, APK built"
    },
    {
      "app": "Focus Sprints",
      "version": "0.1.0",
      "parent": null,
      "note": "baseline before the automatic improvement (source only)"
    },
    {
      "app": "MicroHabit Loop",
      "version": "0.1.0",
      "parent": null,
      "note": "first successful build; the first run failed on tests, auto-repair fixed it"
    },
    {
      "app": "Dodge Drift",
      "version": "0.1.0",
      "parent": null,
      "note": "first build, 9 tests passed"
    },
    {
      "app": "Split Quick",
      "version": "0.1.0",
      "parent": null,
      "note": "first successful build"
    }
  ],
  "downloads": [
    {
      "name": "octavera-microhabit-loop-debugsigned.apk",
      "app": "MicroHabit Loop",
      "bytes": 50082002,
      "sha": "5e4f2961...00133db"
    },
    {
      "name": "dodge-drift-0.1.0-debugsigned.apk",
      "app": "Dodge Drift",
      "bytes": 44723482,
      "sha": "679c758f...71c2e8a"
    },
    {
      "name": "split-quick-0.1.0-debugsigned.apk",
      "app": "Split Quick",
      "bytes": 49426750,
      "sha": "dcd70763...dd9ae64b"
    },
    {
      "name": "focus-sprints-0.1.0-debugsigned.apk",
      "app": "Focus Sprints",
      "bytes": 49065686,
      "sha": "1444c12d...1976ccd"
    },
    {
      "name": "focus-sprints-0.1.1-debugsigned.apk",
      "app": "Focus Sprints",
      "bytes": 49163898,
      "sha": "3a465777...265531b"
    }
  ]
}
''';

void main() {
  setUp(() => backendScreensLive = false);
  setUp(() {
    setLocale('en');
    // The root bundle caches asset futures per test zone; a cached future
    // from an earlier test never completes inside a later one, which left a
    // loading spinner animating forever. Clear the cache per test.
    rootBundle.clear();
  });

  testWidgets('scoring port: fixture idea scores match the backend formulas', (tester) async {
    // Medians 8,7,6,6,9,9,5,7 -> points 12,10.5,9,9,9,9,5,7 = 70.5,
    // Python banker's rounding -> 70 (band "strong").
    expect(scoring.overallScore(waterRatings), 70);
    expect(scoring.bandFor(70), 'strong');
    expect(scoring.overallScore(focusTimerRatings), 58);
    expect(scoring.bandFor(58), 'good');
    expect(scoring.evidenceConfidence(waterEvidence), 53);
  });

  testWidgets('dashboard clean version: one real stat, no fake numbers', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    // No SAMPLE DATA chip and none of the old invented stats.
    expect(find.text('SAMPLE DATA'), findsNothing);
    for (final label in [
      'Total ideas', 'Approved ideas', 'Rejected ideas', 'Apps generated',
      'Successful builds', 'Failed builds', 'Active manager tasks',
    ]) {
      expect(find.text(label.toUpperCase()), findsNothing, reason: label);
    }
    // The only tile is the real saved-ideas count on this device: 0 fresh.
    expect(find.text('SAVED IDEAS'), findsOneWidget);
    expect(find.text('Saved on this device'), findsOneWidget);
    expect(find.text('LATEST IDEAS'), findsOneWidget);
    expect(find.text('No ideas yet. Generate new ideas and they will show up here.'), findsOneWidget);
    expect(find.text('Water Reminder'), findsNothing);
  });

  testWidgets('managers tab shows all 8 manager cards', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Managers'));
    await tester.pumpAndSettle();
    expect(find.byType(ManagerCard), findsNWidgets(8));
    expect(find.text('CEO / Executive Director'), findsOneWidget);
  });

  testWidgets('score detail computes the score and shows the report sections', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(testApp(ScoreDetailScreen(idea: waterIdea())));
    await tester.pumpAndSettle();
    expect(find.text('70'), findsOneWidget); // ring value
    expect(find.text('100'), findsOneWidget); // ring max
    expect(find.text('53%'), findsOneWidget); // evidence confidence
    expect(find.text('Strong idea: candidate for development'), findsWidgets); // chip + recommendation card
    expect(find.text('Problem importance'), findsOneWidget);
    expect(find.text('Long-term scalability'), findsOneWidget);
    expect(find.text('12'), findsOneWidget); // criterion points (value)
    expect(find.text('15'), findsNWidgets(4)); // weights of the four 15-point criteria
    expect(find.text('BUSINESS DIRECTOR: REJECT'), findsOneWidget); // votes
    expect(find.text('Weak monetization'), findsOneWidget);
    expect(find.text('Many free competitors'), findsOneWidget);
    expect(find.text('RECOMMENDATION'), findsOneWidget);
  });

  testWidgets('Arabic locale: RTL, Arabic strings and Arabic-Indic digits', (tester) async {
    setLocale('ar');
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    final context = tester.element(find.byType(Scaffold).first);
    expect(Directionality.of(context), TextDirection.rtl);
    // Clean version: no sample banner, no invented stats; the real saved
    // ideas tile shows ٠ on a fresh install.
    expect(find.text('بيانات تجريبية'), findsNothing);
    expect(find.text('إجمالي الأفكار'), findsNothing);
    expect(find.text('الأفكار المحفوظة'), findsWidgets);
    expect(find.text('٠'), findsOneWidget); // saved ideas count in Arabic-Indic digits
    expect(find.text('تذكير شرب الماء'), findsNothing);
  });

  testWidgets('builds tab clean version: honest empty state, no saved plan', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Builds'));
    await tester.pumpAndSettle();
    expect(find.text('MicroHabit Loop'), findsNothing); // saved plan is gone
    expect(find.text('SAVED RUN'), findsNothing);
    expect(find.text('The backend does not store the build blueprint yet. Real build steps show in the Progress tab.'), findsOneWidget);
  });

  testWidgets('downloads: details shows the app idea, delete removes the row', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(testApp(Scaffold(body: AppsScreen(initialTab: 2, json: appsPayload))));
    await tester.pumpAndSettle();
    expect(find.text('octavera-microhabit-loop-debugsigned.apk'), findsOneWidget);
    // details (i) shows the real idea of the app
    await tester.tap(find.byIcon(Icons.info_outline).first);
    await tester.pumpAndSettle();
    expect(find.text('THE IDEA'), findsOneWidget);
    expect(find.textContaining('minimalist habit tracker'), findsOneWidget);
    await tester.tapAt(const Offset(200, 100)); // tap above the sheet to dismiss it
    await tester.pumpAndSettle();
    // delete (x) removes the row from the list
    await tester.tap(find.byIcon(Icons.close).first);
    await tester.pumpAndSettle();
    expect(find.text('octavera-microhabit-loop-debugsigned.apk'), findsNothing);
    expect(find.textContaining('Removed from the list'), findsOneWidget);
  });

  testWidgets('providers screen shows the real chain and saved usage', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.menu));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Providers'));
    await tester.pumpAndSettle();
    expect(find.text('FALLBACK CHAIN'), findsOneWidget);
    expect(find.text('Gemini'), findsOneWidget);
    expect(find.text('Ollama'), findsOneWidget);
    expect(find.text('17 calls · 20076 tokens'), findsOneWidget); // real saved usage
    expect(find.text('SAVED RUN'), findsOneWidget);
  });

  testWidgets('settings screen: language switch works, rest is honest info', (tester) async {
    tallSurface(tester);
    backendHealthChecker = () async => '0.1.0'; // stub: no network in tests
    addTearDown(() => backendHealthChecker = defaultBackendHealthCheck);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.menu));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Settings'));
    await tester.pumpAndSettle();
    expect(find.text('APP VERSION'), findsOneWidget);
    expect(find.textContaining('Connected: backend is live'), findsOneWidget); // live backend (stubbed health check)
    await tester.tap(find.text('العربية'));
    await tester.pumpAndSettle();
    expect(localeNotifier.value.languageCode, 'ar');
  });

  testWidgets('logs screen shows a build log from a payload', (tester) async {
    tallSurface(tester);
    final payload = File('assets/data/build_result.json').readAsStringSync();
    await tester.pumpWidget(testApp(LogsScreen(json: payload)));
    await tester.pumpAndSettle();
    expect(find.textContaining('apk: app-release.apk 49,163,898 bytes'), findsOneWidget);
    expect(find.text('SAVED RUN'), findsOneWidget);
  });

  testWidgets('research screen: search box, honest hint, unavailable sources collapsed', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(testApp(const ResearchScreen()));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('research-query')), findsOneWidget);
    expect(find.text('Search'), findsOneWidget);
    expect(find.text('Sources not available (4)'), findsOneWidget);
    expect(find.textContaining('Reddit'), findsNothing); // hidden until expanded
    await tester.tap(find.text('Sources not available (4)'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Reddit'), findsOneWidget);
  });

  testWidgets('apps tab clean version: honest empty state, no saved runs', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Apps'));
    await tester.pumpAndSettle();
    expect(find.text('SAVED RUN'), findsNothing);
    expect(find.text('MicroHabit Loop'), findsNothing);
    expect(find.text('No apps yet. Apps you build show up here.'), findsOneWidget);
  });

  group('bring your own key', () {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    ProviderKeys.resetCacheForTest();
    localeNotifier.value = const Locale('en');
  });

  test('keys are saved, trimmed, mapped to headers and removable', () async {
    expect(await ProviderKeys.hasAny(), isFalse);
    await ProviderKeys.set('groq', '  gsk_test_123 ');
    await ProviderKeys.set('cloudflare', 'cf_tok');
    await ProviderKeys.set('cloudflare_account', 'acc1');
    final h = await ProviderKeys.headers();
    expect(h['X-Groq-Key'], 'gsk_test_123');
    expect(h['X-Cloudflare-Token'], 'cf_tok');
    expect(h['X-Cloudflare-Account'], 'acc1');
    expect(h.containsKey('X-Gemini-Key'), isFalse);
    // persisted on the device
    final p = await SharedPreferences.getInstance();
    expect(p.getString('octavera.provider_key.v1.groq'), 'gsk_test_123');
    await ProviderKeys.set('groq', '');
    expect((await ProviderKeys.headers()).containsKey('X-Groq-Key'), isFalse);
    expect(p.getString('octavera.provider_key.v1.groq'), isNull);
  });

  testWidgets('settings keys card: typing saves a key, shows count, link opens provider page', (tester) async {
    tester.view.physicalSize = const Size(1200, 4000);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);
    Uri? opened;
    urlOpener = (u) async {
      opened = u;
      return true;
    };
    backendHealthChecker = () async => '0.1.0';
    addTearDown(() => backendHealthChecker = defaultBackendHealthCheck);
    await tester.pumpWidget(testApp(const SettingsScreen()));
    await tester.pumpAndSettle();
    expect(find.text('YOUR AI KEYS'), findsOneWidget);
    expect(find.textContaining('No key yet'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('key_gemini')), 'gem-test-key');
    await tester.pumpAndSettle();
    expect(find.text('Saved keys: 1'), findsOneWidget);
    expect((await ProviderKeys.headers())['X-Gemini-Key'], 'gem-test-key');
    await tester.tap(find.byKey(const Key('keylink_groq')));
    await tester.pumpAndSettle();
    expect(opened.toString(), 'https://console.groq.com/keys');
  });

  testWidgets('settings keys card in Arabic', (tester) async {
    tester.view.physicalSize = const Size(1200, 4000);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);
    localeNotifier.value = const Locale('ar');
    addTearDown(() => localeNotifier.value = const Locale('en'));
    backendHealthChecker = () async => '0.1.0';
    addTearDown(() => backendHealthChecker = defaultBackendHealthCheck);
    await tester.pumpWidget(testApp(const SettingsScreen(), locale: const Locale('ar')));
    await tester.pumpAndSettle();
    expect(find.text('مفاتيحك للذكاء الاصطناعي'), findsOneWidget);
    expect(find.textContaining('ما في مفتاح بعد'), findsOneWidget);
  });
  });
}
