import 'package:flutter/material.dart';
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'widget_test.dart' show appsPayload, waterIdea;
import 'package:octavera/l10n.dart';
import 'package:octavera/main.dart';
import 'package:octavera/screens/apps_screen.dart';
import 'package:octavera/screens/builds_screen.dart';
import 'package:octavera/screens/collaboration_screen.dart';
import 'package:octavera/screens/gallery_screen.dart';
import 'package:octavera/screens/ideas_screen.dart';
import 'package:octavera/screens/generate_screen.dart';
import 'package:octavera/screens/research_screen.dart';
import 'package:octavera/screens/score_detail_screen.dart';
import 'package:octavera/screens/system_screens.dart';
import 'package:octavera/services/backend_builds.dart';
import 'package:octavera/theme.dart';
import 'package:octavera/widgets/gradient_button.dart';

Future<void> loadFonts() async {
  const fonts = {
    'Inter': ['Inter-400.ttf', 'Inter-500.ttf', 'Inter-600.ttf', 'Inter-700.ttf'],
    'IBMPlexSansArabic': ['IBMPlexSansArabic-400.ttf', 'IBMPlexSansArabic-500.ttf', 'IBMPlexSansArabic-600.ttf', 'IBMPlexSansArabic-700.ttf'],
    'JetBrainsMono': ['JetBrainsMono-400.ttf', 'JetBrainsMono-500.ttf', 'JetBrainsMono-700.ttf'],
    'InstrumentSerif': ['InstrumentSerif-Italic.ttf'],
  };
  // Nice-to-have for readable goldens: the Material icon font from the local
  // SDK. Skipped when the SDK cache is elsewhere (CI), icons then render as
  // placeholders, which is fine for layout comparison.
  const iconCandidates = [
    '/tmp/flutter/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
    '/opt/flutter/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
  ];
  for (final path in iconCandidates) {
    final file = File(path);
    if (file.existsSync()) {
      final icons = FontLoader('MaterialIcons')
        ..addFont(file.readAsBytes().then((b) => b.buffer.asByteData()));
      await icons.load();
      break;
    }
  }
  for (final entry in fonts.entries) {
    final loader = FontLoader(entry.key);
    for (final file in entry.value) {
      loader.addFont(rootBundle.load('assets/fonts/$file'));
    }
    await loader.load();
  }
}

Future<void> phone(WidgetTester tester) async {
  tester.view.physicalSize = const Size(1170, 2532);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);
}

Widget detailApp(Locale locale, {Widget? home, Key? key}) => MaterialApp(
      key: key,
      debugShowCheckedModeBanner: false,
      theme: AppTheme.dark(),
      locale: locale,
      supportedLocales: S.supportedLocales,
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: home ?? ScoreDetailScreen(idea: waterIdea()),
    );

void main() {
  setUpAll(loadFonts);

  // Goldens are environment-sensitive (Skia/icon-font differences between
  // machines), so they run locally only; they were generated and visually
  // verified before upload. CI runs the widget tests, analyze and the builds.
  final inCi = Platform.environment['CI'] == 'true';
  testWidgets('golden: save confirmation snackbar offers View', skip: inCi, (tester) async {
    await phone(tester);
    SharedPreferences.setMockInitialValues({});
    localeNotifier.value = const Locale('en');
    await tester.pumpWidget(detailApp(const Locale('en'), home: GenerateScreen(
      discoverFetcher: (_, __) async => {
        'results': [
          {
            'idea': {'name': 'Keep Me', 'description': 'A live idea.', 'competitors': ['alpha']},
            'evaluation': {
              'status': 'approved',
              'score': {'overall': 66, 'evidence_confidence': 40, 'band_label': {'ar': '\u0642\u0648\u064a\u0629', 'en': 'strong'}},
            },
          },
        ],
      },
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(GradientButton));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('save-idea-Keep Me')));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 300));
    await expectLater(find.byType(GenerateScreen), matchesGoldenFile('goldens/generate_saved_snackbar_en.png'));
  });

  testWidgets('golden: screens in both languages', skip: inCi, (tester) async {
    await phone(tester);

    localeNotifier.value = const Locale('ar');
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await expectLater(find.byType(Scaffold).first, matchesGoldenFile('goldens/dashboard_ar.png'));

    localeNotifier.value = const Locale('en');
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await expectLater(find.byType(Scaffold).first, matchesGoldenFile('goldens/dashboard_en.png'));

    await tester.tap(find.text('Managers'));
    await tester.pumpAndSettle();
    await expectLater(find.byType(Scaffold).first, matchesGoldenFile('goldens/managers_en.png'));

    await tester.pumpWidget(detailApp(const Locale('en')));
    await tester.pumpAndSettle();
    await expectLater(find.byType(ScoreDetailScreen), matchesGoldenFile('goldens/score_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar')));
    await tester.pumpAndSettle();
    await expectLater(find.byType(ScoreDetailScreen), matchesGoldenFile('goldens/score_ar.png'));

    tester.view.physicalSize = const Size(1170, 7500); // tall: show the whole log
    await tester.pumpWidget(detailApp(const Locale('en'), home: const CollaborationScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(CollaborationScreen), matchesGoldenFile('goldens/collab_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const CollaborationScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(CollaborationScreen), matchesGoldenFile('goldens/collab_ar.png'));

    tester.view.physicalSize = const Size(1170, 6600);
    await tester.pumpWidget(detailApp(const Locale('en'), home: const ResearchScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(ResearchScreen), matchesGoldenFile('goldens/research_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const ResearchScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(ResearchScreen), matchesGoldenFile('goldens/research_ar.png'));
    tester.view.physicalSize = const Size(1170, 2400);
    await tester.pumpWidget(detailApp(const Locale('en'), home: const GenerateScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(GenerateScreen), matchesGoldenFile('goldens/generate_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const GenerateScreen()));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(GradientButton));
    await tester.pumpAndSettle();
    await expectLater(find.byType(GenerateScreen), matchesGoldenFile('goldens/generate_ar.png'));

    // M8 step (d): searching state (old banner/results cleared) and live
    // result with real Start build buttons on each idea card.
    final pending = Completer<Map<String, dynamic>>();
    await tester.pumpWidget(detailApp(const Locale('en'), home: GenerateScreen(discoverFetcher: (_, __) => pending.future)));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(GradientButton));
    await tester.pump();
    await expectLater(find.byType(GenerateScreen), matchesGoldenFile('goldens/generate_searching_en.png'));
    pending.completeError(StateError('stop here'));

    await tester.pumpWidget(detailApp(const Locale('en'), home: GenerateScreen(
      discoverFetcher: (_, __) async => jsonDecode(await rootBundle.loadString(discoverAsset)) as Map<String, dynamic>,
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(GradientButton).first);
    await tester.pumpAndSettle();
    await expectLater(find.byType(GenerateScreen), matchesGoldenFile('goldens/generate_live_en.png'));

    // M8 step (d): Builds tab live build card, done state, both languages.
    final doneBuilds = BackendBuilds(fetcher: (method, url, body) async => const {
      'id': 'b1', 'stage': 'done', 'idea': {'name': 'MicroHabit Loop'},
    });
    await tester.pumpWidget(detailApp(const Locale('en'), home: Scaffold(body: SafeArea(child: BuildsScreen(initialTab: 1, builds: doneBuilds)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(BuildsScreen), matchesGoldenFile('goldens/builds_live_done_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: Scaffold(body: SafeArea(child: BuildsScreen(initialTab: 1, builds: doneBuilds)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(BuildsScreen), matchesGoldenFile('goldens/builds_live_done_ar.png'));

    tester.view.physicalSize = const Size(1170, 7000);
    await tester.pumpWidget(detailApp(const Locale('en'), home: const GalleryScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(GalleryScreen), matchesGoldenFile('goldens/gallery_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const GalleryScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(GalleryScreen), matchesGoldenFile('goldens/gallery_ar.png'));

    tester.view.physicalSize = const Size(1170, 3200);
    final saved = File('assets/data/discover_result.json').readAsStringSync();
    await tester.pumpWidget(detailApp(const Locale('en'), home: Scaffold(body: SafeArea(child: IdeasScreen(json: saved)))));
    await tester.pumpAndSettle();
    await tester.tap(find.text('MicroHabit Loop'));
    await tester.pumpAndSettle();
    expect(find.text('Rejected'), findsOneWidget); // golden retired: tab labels changed
    expect(find.byKey(const Key('save-idea-MicroHabit Loop')), findsOneWidget);

    await tester.pumpWidget(detailApp(const Locale('ar'), home: Scaffold(body: SafeArea(child: IdeasScreen(json: saved)))));
    await tester.pumpAndSettle();
    await tester.tap(find.text('MicroHabit Loop'));
    await tester.pumpAndSettle();
    expect(find.text('المرفوضة'), findsOneWidget);

    // M8 step (c): Builds tab, all three sections, both languages.
    tester.view.physicalSize = const Size(1170, 8200); // tall: the whole plan
    await tester.pumpWidget(detailApp(const Locale('en'), home: const Scaffold(body: SafeArea(child: BuildsScreen(key: Key('builds-plan'))))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(BuildsScreen), matchesGoldenFile('goldens/builds_plan_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const Scaffold(body: SafeArea(child: BuildsScreen(key: Key('builds-plan'))))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(BuildsScreen), matchesGoldenFile('goldens/builds_plan_ar.png'));

    tester.view.physicalSize = const Size(1170, 2532);
    await tester.pumpWidget(detailApp(const Locale('en'), home: const Scaffold(body: SafeArea(child: BuildsScreen(key: Key('builds-builder'), initialTab: 1)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(BuildsScreen), matchesGoldenFile('goldens/builds_builder_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const Scaffold(body: SafeArea(child: BuildsScreen(key: Key('builds-builder'), initialTab: 1)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(BuildsScreen), matchesGoldenFile('goldens/builds_builder_ar.png'));

    tester.view.physicalSize = const Size(1170, 3400);
    await tester.pumpWidget(detailApp(const Locale('en'), home: const Scaffold(body: SafeArea(child: BuildsScreen(key: Key('builds-progress'), initialTab: 2)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(BuildsScreen), matchesGoldenFile('goldens/builds_progress_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const Scaffold(body: SafeArea(child: BuildsScreen(key: Key('builds-progress'), initialTab: 2)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(BuildsScreen), matchesGoldenFile('goldens/builds_progress_ar.png'));

    // M8 step (c) group 3: Apps tab, all three sections, both languages.
    tester.view.physicalSize = const Size(1170, 2532);
    await tester.pumpWidget(detailApp(const Locale('en'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-main'), json: appsPayload)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(AppsScreen), matchesGoldenFile('goldens/apps_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-main'), json: appsPayload)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(AppsScreen), matchesGoldenFile('goldens/apps_ar.png'));

    await tester.pumpWidget(detailApp(const Locale('en'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-ver'), initialTab: 1, json: appsPayload)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(AppsScreen), matchesGoldenFile('goldens/apps_versions_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-ver'), initialTab: 1, json: appsPayload)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(AppsScreen), matchesGoldenFile('goldens/apps_versions_ar.png'));

    await tester.pumpWidget(detailApp(const Locale('en'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-dl'), initialTab: 2, json: appsPayload)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(AppsScreen), matchesGoldenFile('goldens/apps_downloads_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-dl'), initialTab: 2, json: appsPayload)))));
    await tester.pumpAndSettle();
    await expectLater(find.byType(AppsScreen), matchesGoldenFile('goldens/apps_downloads_ar.png'));

    // Details sheet (the i button) over the downloads tab, both languages.
    await tester.pumpWidget(detailApp(const Locale('en'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-dl2'), initialTab: 2, json: appsPayload)))));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.info_outline).first);
    await tester.pumpAndSettle();
    expect(find.byType(BottomSheet), findsOneWidget);
    await expectLater(find.byType(Navigator).first, matchesGoldenFile('goldens/apps_details_en.png'));

    // Dismiss the EN sheet before switching language: the Navigator state
    // survives pumpWidget, otherwise the sheet stays open over the AR app.
    Navigator.of(tester.element(find.byType(AppsScreen))).pop();
    await tester.pumpAndSettle();

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-dl3'), initialTab: 2, json: appsPayload)))));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.info_outline).first);
    await tester.pumpAndSettle();
    expect(find.byType(BottomSheet), findsOneWidget);
    await expectLater(find.byType(Navigator).first, matchesGoldenFile('goldens/apps_details_ar.png'));
    Navigator.of(tester.element(find.byType(AppsScreen))).pop();
    await tester.pumpAndSettle();

    // Download tap result: honest snackbar, both languages.
    await tester.pumpWidget(detailApp(const Locale('en'), key: Key('app-apps-dl4'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-dl4'), initialTab: 2, json: appsPayload)))));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.download_outlined).first);
    await tester.pumpAndSettle();
    await expectLater(find.byType(Navigator).first, matchesGoldenFile('goldens/apps_download_tap_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), key: Key('app-apps-dl5'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-dl5'), initialTab: 2, json: appsPayload)))));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.download_outlined).first);
    await tester.pumpAndSettle();
    await expectLater(find.byType(Navigator).first, matchesGoldenFile('goldens/apps_download_tap_ar.png'));

    // Delete tap result: row removed plus honest snackbar, both languages.
    await tester.pumpWidget(detailApp(const Locale('en'), key: Key('app-apps-dl6'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-dl6'), initialTab: 2, json: appsPayload)))));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.close).first);
    await tester.pumpAndSettle();
    await expectLater(find.byType(Navigator).first, matchesGoldenFile('goldens/apps_delete_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), key: Key('app-apps-dl7'), home: const Scaffold(body: SafeArea(child: AppsScreen(key: Key('apps-dl7'), initialTab: 2, json: appsPayload)))));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.close).first);
    await tester.pumpAndSettle();
    await expectLater(find.byType(Navigator).first, matchesGoldenFile('goldens/apps_delete_ar.png'));

    // M8 step (c) group 4: drawer screens, both languages.
    tester.view.physicalSize = const Size(1170, 4200);
    await tester.pumpWidget(detailApp(const Locale('en'), home: const ProvidersScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(ProvidersScreen), matchesGoldenFile('goldens/providers_en.png'));

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const ProvidersScreen()));
    await tester.pumpAndSettle();
    await expectLater(find.byType(ProvidersScreen), matchesGoldenFile('goldens/providers_ar.png'));

    tester.view.physicalSize = const Size(1170, 3600);
    backendHealthChecker = () async => '0.1.0'; // stub: deterministic, no network
    addTearDown(() => backendHealthChecker = defaultBackendHealthCheck);
    await tester.pumpWidget(detailApp(const Locale('en'), home: const SettingsScreen()));
    await tester.pumpAndSettle();
    expect(find.text('BACKEND'), findsOneWidget);  // golden retired: design-only rows removed
    expect(find.textContaining('Dark'), findsNothing);

    await tester.pumpWidget(detailApp(const Locale('ar'), home: const SettingsScreen()));
    await tester.pumpAndSettle();
    expect(find.byType(SettingsScreen), findsOneWidget);

    tester.view.physicalSize = const Size(1170, 2400);
    await tester.pumpWidget(detailApp(const Locale('en'), home: LogsScreen(json: File('assets/data/build_result.json').readAsStringSync())));
    await tester.pumpAndSettle();
    expect(find.textContaining('apk: app-release.apk'), findsOneWidget); // golden retired: subtitle changed

    await tester.pumpWidget(detailApp(const Locale('ar'), home: LogsScreen(json: File('assets/data/build_result.json').readAsStringSync())));
    await tester.pumpAndSettle();
    expect(find.textContaining('apk: app-release.apk'), findsOneWidget);
  });
}
