// Free-text discovery topic (owner backlog item 2): the Ideas tab box now
// drives a real discovery with the typed text instead of being ignored.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:octavera/screens/generate_screen.dart';
import 'package:octavera/screens/ideas_screen.dart';
import 'package:octavera/widgets/gradient_button.dart';

import 'start_build_test.dart' show testApp;
import 'widget_test.dart' show setLocale, tallSurface;

Map<String, dynamic> liveDiscover(String name) => {
      'results': [
        {
          'idea': {
            'name': name,
            'description': 'd',
            'problem': 'p',
            'audience': 'a',
            'features': ['f1'],
            'category': 'productivity',
            'differentiation': 'x',
            'complexity': 'low',
            'search_terms': 't',
          },
          'evaluation': {
            'status': 'approved',
            'score': {
              'overall': 70,
              'band': 'strong',
              'band_label': {'en': 'Strong', 'ar': 'قوية'},
              'points': {},
              'combined_ratings': {},
              'evidence_confidence': 0,
            },
            'manager_reports': const [],
          },
          'research_errors': const {},
        }
      ],
      'duplicates_dropped': 0,
    };

void main() {
  setUp(() => setLocale('en'));

  testWidgets('typed topic is posted as free text', (tester) async {
    tallSurface(tester);
    Map<String, dynamic>? sent;
    await tester.pumpWidget(testApp(GenerateScreen(
      initialText: 'kids habit reminders',
      discoverFetcher: (url, body) async {
        sent = body;
        return liveDiscover('Topic Idea');
      },
    )));
    await tester.pumpAndSettle();
    // Topic field is visible and prefilled.
    final topicField = find.widgetWithText(TextField, 'kids habit reminders');
    expect(topicField, findsOneWidget);
    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pumpAndSettle(const Duration(seconds: 3));
    expect(sent, {'text': 'kids habit reminders', 'count': 2});
    expect(find.text('Topic Idea'), findsOneWidget);
  });

  testWidgets('empty topic keeps the default category body', (tester) async {
    tallSurface(tester);
    Map<String, dynamic>? sent;
    await tester.pumpWidget(testApp(GenerateScreen(
      discoverFetcher: (url, body) async {
        sent = body;
        return liveDiscover('Default Idea');
      },
    )));
    await tester.pumpAndSettle();
    // No topic field when nothing was typed.
    expect(find.widgetWithText(TextField, 'Discovery topic'), findsNothing);
    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pumpAndSettle(const Duration(seconds: 3));
    expect(sent, {'category': 'personal_organization', 'count': 2});
  });

  testWidgets('Ideas tab hands the typed text to the Generate screen', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(testApp(const Scaffold(body: IdeasScreen(json: '{"results": []}'))));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'water drinking reminders');
    await tester.tap(find.byIcon(Icons.auto_awesome));
    await tester.pumpAndSettle();
    expect(find.byType(GenerateScreen), findsOneWidget);
    expect(find.widgetWithText(TextField, 'water drinking reminders'), findsOneWidget);
  });
}
