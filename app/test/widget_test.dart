import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:octavera/data/sample_data.dart';
import 'package:octavera/data/scoring.dart' as scoring;
import 'package:octavera/main.dart';
import 'package:octavera/screens/system_screens.dart';
import 'package:octavera/widgets/manager_card.dart';

void setLocale(String code) => localeNotifier.value = Locale(code);

/// ListViews build lazily; give tests a tall surface so every section exists.
void tallSurface(WidgetTester tester) {
  tester.view.physicalSize = const Size(1200, 3200);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

void main() {
  setUp(() {
    setLocale('en');
    // The root bundle caches asset futures per test zone; a cached future
    // from an earlier test never completes inside a later one, which left a
    // loading spinner animating forever. Clear the cache per test.
    rootBundle.clear();
  });

  testWidgets('scoring port: sample idea scores match the backend formulas', (tester) async {
    // Medians 8,7,6,6,9,9,5,7 -> points 12,10.5,9,9,9,9,5,7 = 70.5,
    // Python banker's rounding -> 70 (band "strong").
    expect(scoring.overallScore(sampleIdeas[0].ratings), 70);
    expect(scoring.bandFor(70), 'strong');
    expect(scoring.overallScore(sampleIdeas[1].ratings), 58);
    expect(scoring.bandFor(58), 'good');
    expect(scoring.evidenceConfidence(sampleIdeas[0].evidenceStrength), 53);
  });

  testWidgets('dashboard shows the sample banner and all 7 stats', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    expect(find.text('SAMPLE DATA'), findsWidgets);
    for (final label in [
      'Total ideas', 'Approved ideas', 'Rejected ideas', 'Apps generated',
      'Successful builds', 'Failed builds', 'Active manager tasks',
    ]) {
      expect(find.text(label.toUpperCase()), findsOneWidget, reason: label);
    }
    expect(find.text('LATEST IDEAS'), findsOneWidget);
    expect(find.text('Water Reminder'), findsOneWidget);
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
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Water Reminder'));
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
    expect(find.text('بيانات تجريبية'), findsWidgets);
    expect(find.text('إجمالي الأفكار'), findsOneWidget);
    expect(find.text('١٢'), findsOneWidget); // total ideas in Arabic-Indic digits
    await tester.tap(find.text('تذكير شرب الماء'));
    await tester.pumpAndSettle();
    expect(find.text('٧٠'), findsOneWidget); // ring value
    expect(find.text('فكرة قوية: مرشحة للتطوير'), findsWidgets);
  });

  testWidgets('builds tab shows the saved real plan, labelled as saved', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Builds'));
    await tester.pumpAndSettle();
    expect(find.text('MicroHabit Loop'), findsOneWidget); // real saved plan
    expect(find.text('SAVED RUN'), findsOneWidget); // honest label
    expect(find.text('USER STORIES'), findsOneWidget);
    expect(find.text('US-1'), findsOneWidget);
  });

  testWidgets('downloads: details shows the app idea, delete removes the row', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Apps'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Downloads'));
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
    expect(find.text('debug-signed'), findsOneWidget);
    await tester.tap(find.text('العربية'));
    await tester.pumpAndSettle();
    expect(localeNotifier.value.languageCode, 'ar');
  });

  testWidgets('logs screen shows the saved real build log', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.menu));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Logs'));
    await tester.pumpAndSettle();
    expect(find.textContaining('apk: app-release.apk 49,163,898 bytes'), findsOneWidget);
    expect(find.text('SAVED RUN'), findsOneWidget);
  });

  testWidgets('apps tab shows the saved real apps, labelled as saved', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Apps'));
    await tester.pumpAndSettle();
    expect(find.text('SAVED RUN'), findsOneWidget); // honest label
    expect(find.text('MicroHabit Loop'), findsOneWidget);
    expect(find.text('Dodge Drift'), findsOneWidget);
    expect(find.text('Focus Sprints'), findsOneWidget);
  });
}
