import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:octavera/main.dart';
import 'package:octavera/screens/builds_screen.dart';
import 'package:octavera/screens/generate_screen.dart';
import 'package:octavera/services/backend_builds.dart';
import 'package:octavera/widgets/gradient_button.dart';

import 'start_build_test.dart' show liveDiscover, testApp, tallSurface;

/// Grey-screen fix: a discover result the app cannot fully score or read must
/// never blank the screen. Plus the saved-run Builder Start build button.

Map<String, dynamic> result(String name, {Object? score, Object? competitors = const ['a'], String status = 'blocked'}) => {
      'idea': {'name': name, 'description': 'Desc of $name.', 'competitors': competitors},
      'evaluation': {'status': status, 'score': score},
    };

Map<String, dynamic> goodScore() => {
      'overall': 71,
      'evidence_confidence': 40,
      'band_label': {'ar': 'قوية', 'en': 'strong'},
    };

Future<void> runSearch(WidgetTester tester, Map<String, dynamic> data, {BackendBuilds? builds}) async {
  tallSurface(tester);
  await tester.pumpWidget(testApp(GenerateScreen(discoverFetcher: (_, __) async => data, builds: builds)));
  await tester.pumpAndSettle();
  await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
  await tester.pumpAndSettle();
}

void main() {
  setUp(() {
    localeNotifier.value = const Locale('en');
    rootBundle.clear();
  });

  testWidgets('REPRO: a result with score null (manager failed) renders, no crash', (tester) async {
    await runSearch(tester, {
      'results': [result('Blocked Idea'), result('Scored Idea', score: goodScore(), status: 'approved')],
    }, builds: BackendBuilds(fetcher: (m, u, b) async => {}));
    expect(tester.takeException(), isNull);
    expect(find.text('LIVE result from the backend'), findsOneWidget);
    expect(find.text('Blocked Idea'), findsOneWidget);
    expect(find.text('No score: a manager failed during evaluation (status: blocked). A build cannot start.'), findsOneWidget);
    // The blocked idea cannot start a build; the scored one can.
    expect(find.byKey(const Key('start-build-Blocked Idea')), findsNothing);
    expect(find.byKey(const Key('start-build-Scored Idea')), findsOneWidget);
    expect(find.text('Scored Idea'), findsOneWidget);
    expect(find.text('71/100'), findsOneWidget);
  });

  testWidgets('malformed results never crash: missing evaluation, null competitors, no results key', (tester) async {
    await runSearch(tester, {
      'results': [
        {'idea': {'name': 'No Eval'}},
        result('Null Competitors', score: goodScore(), competitors: null, status: 'approved'),
        'not a map',
        {'evaluation': {'status': 'x'}},
      ],
    });
    expect(tester.takeException(), isNull);
    expect(find.text('No Eval'), findsOneWidget);
    expect(find.text('Null Competitors'), findsOneWidget);

    await runSearch(tester, {'category': 'x'});
    expect(tester.takeException(), isNull);
    // A live run with no results shows the live banner and no crash.
    expect(find.text('LIVE result from the backend'), findsOneWidget);
  });

  testWidgets('a normal live result is unchanged', (tester) async {
    await runSearch(tester, liveDiscover('Fresh Live Idea'), builds: BackendBuilds(fetcher: (m, u, b) async => {}));
    expect(tester.takeException(), isNull);
    expect(find.text('Fresh Live Idea'), findsOneWidget);
    expect(find.text('66/100'), findsOneWidget);
    expect(find.byKey(const Key('start-build-Fresh Live Idea')), findsOneWidget);
  });

  testWidgets('Arabic: blocked card shows the Arabic line', (tester) async {
    localeNotifier.value = const Locale('ar');
    tallSurface(tester);
    await tester.pumpWidget(testApp(
      GenerateScreen(discoverFetcher: (_, __) async => {'results': [result('X')]}),
      locale: const Locale('ar'),
    ));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(GradientButton, 'ولّد أفكاراً'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(find.textContaining('فشل أحد المدراء'), findsOneWidget);
  });

  testWidgets('release error widget is readable text instead of a grey box', (tester) async {
    final old = ErrorWidget.builder;
    ErrorWidget.builder = readableErrorBuilder;
    addTearDown(() => ErrorWidget.builder = old);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: Builder(builder: (_) => throw StateError('boom')))));
    expect(tester.takeException(), isA<StateError>());
    expect(find.textContaining('Something went wrong while showing this screen'), findsOneWidget);
    expect(find.textContaining('حدث خطأ'), findsOneWidget);
    expect(find.textContaining('boom'), findsOneWidget);
  });

  group('saved-run Builder Start build', () {
    /// Clean version: the saved-run builder card only renders for an injected
    /// payload now, so these tests inject one explicitly.
    String savedBuildPayload() => jsonEncode({
          'app': 'Focus Sprints',
          'run': '47439369925',
          'log': ['apk: app-release.apk 49,163,898 bytes, SHA-256 3a465777abc265531b', 'signing: Flutter debug key'],
          'source': 'source: test payload',
          'stages': [],
          'versions': [],
        });

    Future<List<Map<String, dynamic>?>> tapStart(WidgetTester tester, Future<Map<String, dynamic>> Function(String, Uri, Map<String, dynamic>?) post) async {
      tallSurface(tester);
      final posts = <Map<String, dynamic>?>[];
      final builds = BackendBuilds(fetcher: (method, url, body) async {
        if (method == 'POST') {
          posts.add(body);
          return post(method, url, body);
        }
        throw BuildException(404, 'no builds yet');
      });
      await tester.pumpWidget(testApp(Scaffold(body: BuildsScreen(initialTab: 1, builds: builds, buildJson: savedBuildPayload()))));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(GradientButton, 'Start build'));
      await tester.pumpAndSettle();
      return posts;
    }

    testWidgets('posts the idea file for the saved app and confirms', (tester) async {
      final posts = await tapStart(tester, (m, u, b) async => {
            'id': 'focus-sprints-1', 'stage': 'queued', 'idea': {'name': 'Focus Sprints'},
          });
      expect(posts, [
        {'idea_file': 'idea_focussprints.json'}
      ]);
      expect(find.text('Build started through the backend'), findsOneWidget);
    });

    testWidgets('503 says the token is missing (a real backend answer)', (tester) async {
      await tapStart(tester, (m, u, b) async => throw BuildException(503, 'x'));
      expect(find.text('Starting builds from the app is not set up yet: the GitHub token is missing on the backend.'), findsOneWidget);
    });

    testWidgets('409 says a build is already active', (tester) async {
      await tapStart(tester, (m, u, b) async => throw BuildException(409, 'x'));
      expect(find.text('A build is already active. Wait for it to finish first.'), findsOneWidget);
    });

    testWidgets('without a backend client the button keeps the honest fallback', (tester) async {
      tallSurface(tester);
      await tester.pumpWidget(testApp(Scaffold(body: BuildsScreen(initialTab: 1, buildJson: savedBuildPayload()))));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(GradientButton, 'Start build'));
      await tester.pumpAndSettle();
      expect(find.textContaining('needs a GitHub token on the backend'), findsOneWidget);
    });
  });

  testWidgets('golden: blocked card next to a scored card (en)', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(testApp(GenerateScreen(
      discoverFetcher: (_, __) async => {
        'results': [result('Blocked Idea'), result('Scored Idea', score: goodScore(), status: 'approved')],
      },
      builds: BackendBuilds(fetcher: (m, u, b) async => {}),
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pumpAndSettle();
    await expectLater(find.byType(Scaffold).first, matchesGoldenFile('goldens/generate_blocked_en.png'));
  });
}
