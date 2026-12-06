import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle, SystemChannels;
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:octavera/l10n.dart';
import 'package:octavera/main.dart';
import 'package:octavera/screens/builds_screen.dart';
import 'package:octavera/screens/generate_screen.dart';
import 'package:octavera/services/backend_builds.dart';
import 'package:octavera/theme.dart';
import 'package:octavera/widgets/gradient_button.dart';

/// M8 step (d): real Start build flow and the Generate searching state.

Map<String, dynamic> liveDiscover(String name) => {
      'results': [
        {
          'idea': {
            'name': name,
            'description': 'A test idea from a live run.',
            'competitors': ['alpha', 'beta'],
          },
          'evaluation': {
            'status': 'approved',
            'score': {
              'overall': 66,
              'evidence_confidence': 40,
              'band_label': {'ar': 'قوية', 'en': 'strong'},
            },
          },
        },
      ],
    };

Map<String, dynamic> buildStatus(String stage, {String id = 'b1', String name = 'Live Idea'}) => {
      'id': id,
      'stage': stage,
      'idea': {'name': name},
      'failed_step': stage == 'failed' ? 'flutter test' : null,
    };

Widget testApp(Widget home, {Locale locale = const Locale('en')}) => MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: AppTheme.dark(),
      locale: locale,
      supportedLocales: S.supportedLocales,
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: home,
    );

void tallSurface(WidgetTester tester) {
  tester.view.physicalSize = const Size(1200, 3200);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

void main() {
  setUp(() {
    localeNotifier.value = const Locale('en');
    rootBundle.clear();
  });

  testWidgets('new search clears the banner and results, shows searching, restores on arrival', (tester) async {
    tallSurface(tester);
    final completer = Completer<Map<String, dynamic>>();
    await tester.pumpWidget(testApp(GenerateScreen(discoverFetcher: (_, __) => completer.future)));
    await tester.pumpAndSettle();
    // Clean version: no saved run, the honest idle hint shows before a search.
    expect(find.text('Run discovery with the managers to see real ideas here.'), findsOneWidget);
    expect(find.text('IDEAS AND SCORES'), findsNothing);

    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pump();
    await tester.pump();
    // The idle hint is gone; the searching card shows instead.
    expect(find.text('searching and filtering...'), findsOneWidget);
    expect(find.text('Run discovery with the managers to see real ideas here.'), findsNothing);
    expect(find.text('IDEAS AND SCORES'), findsNothing);

    completer.complete(liveDiscover('Fresh Live Idea'));
    await tester.pumpAndSettle();
    expect(find.text('searching and filtering...'), findsNothing);
    expect(find.text('LIVE result from the backend'), findsOneWidget);
    expect(find.text('Fresh Live Idea'), findsOneWidget);
    expect(find.text('IDEAS AND SCORES'), findsOneWidget);
  });

  testWidgets('failed search keeps the results cleared and shows the error', (tester) async {
    tallSurface(tester);
    final completer = Completer<Map<String, dynamic>>();
    await tester.pumpWidget(testApp(GenerateScreen(discoverFetcher: (_, __) => completer.future)));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pump();
    completer.completeError(Exception('backend down'));
    await tester.pumpAndSettle();
    expect(find.text('searching and filtering...'), findsNothing);
    expect(find.textContaining('Request failed'), findsOneWidget);
    // No live banner appeared.
    expect(find.text('LIVE result from the backend'), findsNothing);
  });

  testWidgets('Start build on a live idea posts the idea and confirms', (tester) async {
    tallSurface(tester);
    Map<String, dynamic>? sentIdea;
    String? sentMethod;
    final builds = BackendBuilds(fetcher: (method, url, body) async {
      sentMethod = method;
      sentIdea = (body?['idea'] as Map?)?.cast<String, dynamic>();
      return buildStatus('queued');
    });
    await tester.pumpWidget(testApp(GenerateScreen(
      discoverFetcher: (_, __) async => liveDiscover('Fresh Live Idea'),
      builds: builds,
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('start-build-Fresh Live Idea')));
    await tester.pumpAndSettle();
    expect(sentMethod, 'POST');
    expect(sentIdea?['name'], 'Fresh Live Idea');
    expect(find.text('Build started through the backend'), findsOneWidget);
  });

  testWidgets('Start build shows the honest busy message on 409', (tester) async {
    tallSurface(tester);
    final builds = BackendBuilds(fetcher: (method, url, body) async =>
        throw BuildException(409, 'a build is already active'));
    await tester.pumpWidget(testApp(GenerateScreen(
      discoverFetcher: (_, __) async => liveDiscover('Fresh Live Idea'),
      builds: builds,
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('start-build-Fresh Live Idea')));
    await tester.pumpAndSettle();
    expect(find.text('A build is already active. Wait for it to finish first.'), findsOneWidget);
  });

  testWidgets('Start build explains the missing token on 503', (tester) async {
    tallSurface(tester);
    final builds = BackendBuilds(fetcher: (method, url, body) async =>
        throw BuildException(503, 'github token not configured'));
    await tester.pumpWidget(testApp(GenerateScreen(
      discoverFetcher: (_, __) async => liveDiscover('Fresh Live Idea'),
      builds: builds,
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('start-build-Fresh Live Idea')));
    await tester.pumpAndSettle();
    expect(find.text('Starting builds from the app is not set up yet: the GitHub token is missing on the backend.'), findsOneWidget);
  });

  testWidgets('Builds tab shows the live card, polls to done, download copies the link', (tester) async {
    tallSurface(tester);
    var latestCalls = 0;
    final builds = BackendBuilds(fetcher: (method, url, body) async {
      latestCalls++;
      // First load is active; the first poll finds it done.
      return latestCalls == 1 ? buildStatus('generating') : buildStatus('done');
    });
    await tester.pumpWidget(testApp(Scaffold(body: BuildsScreen(
      initialTab: 1,
      builds: builds,
      pollInterval: const Duration(seconds: 1),
    ))));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('live-build-card')), findsOneWidget);
    expect(find.text('LIVE BUILD'), findsOneWidget);
    expect(find.text('Generating code'), findsWidgets);
    expect(find.text('Checking the build status every 20 seconds until it finishes.'), findsOneWidget);

    await tester.pump(const Duration(seconds: 1));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('download-apk')), findsOneWidget);

    String? clipped;
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'Clipboard.setData') {
        clipped = (call.arguments as Map)['text'] as String?;
      }
      return null;
    });
    await tester.tap(find.byKey(const Key('download-apk')));
    await tester.pumpAndSettle();
    expect(clipped, 'https://octavera-515q.onrender.com/api/v1/builds/b1/apk');
    expect(find.text('Download link copied. Open it in a browser to install the APK.'), findsOneWidget);
  });

  testWidgets('Builds tab shows the failing step on a failed build', (tester) async {
    tallSurface(tester);
    final builds = BackendBuilds(fetcher: (method, url, body) async => buildStatus('failed'));
    await tester.pumpWidget(testApp(Scaffold(body: BuildsScreen(initialTab: 1, builds: builds))));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('live-build-card')), findsOneWidget);
    expect(find.textContaining('Failed at step:'), findsOneWidget);
    expect(find.textContaining('flutter test'), findsOneWidget);
    expect(find.byKey(const Key('download-apk')), findsNothing);
  });

  testWidgets('Builds tab stays quiet when no builds exist (404)', (tester) async {
    tallSurface(tester);
    final builds = BackendBuilds(fetcher: (method, url, body) async =>
        throw BuildException(404, 'no builds yet'));
    await tester.pumpWidget(testApp(Scaffold(body: BuildsScreen(initialTab: 1, builds: builds))));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('live-build-card')), findsNothing);
    // Clean version: no saved-run card; the honest empty state shows instead.
    expect(find.text('No build results yet. Start a build from the Generate screen and it shows up here.'), findsOneWidget);
  });

  testWidgets('BackendBuilds URL and payload helpers are sane', (tester) async {
    final builds = BackendBuilds(baseUrl: 'https://example.test/');
    expect(builds.apkUrl('b9').toString(), 'https://example.test/api/v1/builds/b9/apk');
    // jsonEncode of an idea map is what start() sends.
    final result = (liveDiscover('X')['results'] as List).first as Map<String, dynamic>;
    final idea = result['idea'] as Map<String, dynamic>;
    expect(jsonDecode(jsonEncode({'idea': idea}))['idea']['name'], 'X');
  });

  testWidgets('a new build start resets the stale live card and refetches', (tester) async {
    tallSurface(tester);
    var latestCalls = 0;
    final builds = BackendBuilds(fetcher: (method, url, body) async {
      latestCalls++;
      // First load: an old finished build. After the event: the new queued run.
      return latestCalls == 1
          ? buildStatus('done', id: 'old1', name: 'Old Idea')
          : buildStatus('queued', id: 'new2', name: 'New Idea');
    });
    await tester.pumpWidget(testApp(Scaffold(body: BuildsScreen(
      initialTab: 1,
      builds: builds,
      pollInterval: const Duration(minutes: 1),
    ))));
    await tester.pumpAndSettle();
    // Old done card is showing its download button.
    expect(find.byKey(const Key('live-build-card')), findsOneWidget);
    expect(find.byKey(const Key('download-apk')), findsOneWidget);
    expect(find.textContaining('Old Idea'), findsOneWidget);

    // A build starts elsewhere in the app: the stale card resets at once.
    BuildsEvents.buildStarted('New Idea');
    await tester.pump();
    expect(find.byKey(const Key('download-apk')), findsNothing);
    expect(find.textContaining('New Idea'), findsWidgets);

    // The refetch then swaps in the real backend state for the new run.
    await tester.pumpAndSettle();
    expect(latestCalls, greaterThanOrEqualTo(2));
    expect(find.byKey(const Key('live-build-card')), findsOneWidget);
    expect(find.text('Queued'), findsWidgets);
  });
}
