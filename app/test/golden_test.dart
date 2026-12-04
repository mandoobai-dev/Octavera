import 'package:flutter/material.dart';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:octavera/data/sample_data.dart';
import 'package:octavera/l10n.dart';
import 'package:octavera/main.dart';
import 'package:octavera/screens/score_detail_screen.dart';
import 'package:octavera/theme.dart';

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

Widget detailApp(Locale locale) => MaterialApp(
      theme: AppTheme.dark(),
      locale: locale,
      supportedLocales: S.supportedLocales,
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: ScoreDetailScreen(idea: sampleIdeas.first),
    );

void main() {
  setUpAll(loadFonts);

  // Goldens are environment-sensitive (Skia/icon-font differences between
  // machines), so they run locally only; they were generated and visually
  // verified before upload. CI runs the widget tests, analyze and the builds.
  final inCi = Platform.environment['CI'] == 'true';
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
  });
}
