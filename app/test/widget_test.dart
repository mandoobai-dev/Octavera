import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:octavera/data/sample_data.dart';
import 'package:octavera/data/scoring.dart' as scoring;
import 'package:octavera/main.dart';
import 'package:octavera/widgets/manager_card.dart';

void setLocale(String code) => localeNotifier.value = Locale(code);

/// ListViews build lazily; give tests a tall surface so every section exists.
void tallSurface(WidgetTester tester) {
  tester.view.physicalSize = const Size(1200, 3200);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

void main() {
  setUp(() => setLocale('en'));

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
      expect(find.text(label), findsOneWidget, reason: label);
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
    expect(find.text('Business Director: Reject'), findsOneWidget); // votes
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

  testWidgets('unbuilt screens are honest placeholders, not fake content', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Builds'));
    await tester.pumpAndSettle();
    expect(find.text('Not built yet'), findsOneWidget);
    expect(find.textContaining('later milestone'), findsOneWidget);
  });
}
