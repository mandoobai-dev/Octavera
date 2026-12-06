
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:octavera/l10n.dart';
import 'package:octavera/main.dart';
import 'package:octavera/screens/dashboard_screen.dart';
import 'package:octavera/screens/generate_screen.dart';
import 'package:octavera/screens/saved_ideas_screen.dart';
import 'package:octavera/services/backend_builds.dart';
import 'package:octavera/services/saved_ideas.dart';
import 'package:octavera/theme.dart';
import 'package:octavera/widgets/gradient_button.dart';

/// Saved ideas (items 5-7): save from Generate, list, build from the list.

Map<String, dynamic> sampleIdea(String name) => {
      'name': name,
      'description': 'A test idea.',
      'features': ['f1'],
    };

Map<String, dynamic> liveDiscover(String name) => {
      'results': [
        {
          'idea': {
            'name': name,
            'description': 'A live idea.',
            'competitors': ['alpha'],
          },
          'evaluation': {
            'status': 'approved',
            'score': {'overall': 66, 'evidence_confidence': 40, 'band_label': {'ar': 'قوية', 'en': 'strong'}},
          },
        },
      ],
    };

Widget testApp(Widget home) => MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: AppTheme.dark(),
      locale: const Locale('en'),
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
    SharedPreferences.setMockInitialValues({});
    savedIdeas = SavedIdeasStore();
    tabRequest.value = null;
  });

  test('store saves, dedupes, removes and persists', () async {
    await savedIdeas.load();
    expect(await savedIdeas.save(sampleIdea('Idea One')), isTrue);
    expect(await savedIdeas.save(sampleIdea('idea one')), isFalse); // dedupe, case-insensitive
    expect(savedIdeas.ideas.value.length, 1);

    // A fresh store over the same prefs sees the saved idea.
    final again = SavedIdeasStore();
    await again.load();
    expect(again.ideas.value.length, 1);
    expect(again.ideas.value.first['name'], 'Idea One');

    await again.remove('IDEA ONE');
    expect(again.ideas.value, isEmpty);
  });

  testWidgets('save button on a live idea stores it and confirms', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(testApp(GenerateScreen(discoverFetcher: (_, __) async => liveDiscover('Keep Me'))));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(GradientButton, 'Generate ideas'));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('save-idea-Keep Me')));
    await tester.pumpAndSettle();
    expect(find.text('Saved in Saved ideas'), findsOneWidget);
    expect(savedIdeas.isSaved('Keep Me'), isTrue);
    expect(find.byIcon(Icons.bookmark), findsOneWidget); // filled after save

    // The confirmation says where it went and jumps there (user feedback, Dec 5).
    await tester.tap(find.text('View'));
    await tester.pumpAndSettle();
    expect(find.byType(SavedIdeasScreen), findsOneWidget);
    expect(find.text('Keep Me'), findsWidgets);
    await tester.pageBack();
    await tester.pumpAndSettle();

    // Let the first snackbar expire so the second tap lands on the icon.
    await tester.pump(const Duration(seconds: 5));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('save-idea-Keep Me')));
    await tester.pumpAndSettle();
    expect(find.text('This idea is already saved'), findsOneWidget);
  });

  testWidgets('dashboard saved-ideas card opens the Saved ideas screen', (tester) async {
    tallSurface(tester);
    await savedIdeas.save(sampleIdea('Idea One'));
    await tester.pumpWidget(testApp(DashboardScreen(onOpenIdea: (_) {}, onSampleReport: () {})));
    await tester.pumpAndSettle();
    expect(find.text('SAVED IDEAS'), findsOneWidget);
    expect(find.text('1'), findsWidgets);
    await tester.tap(find.text('SAVED IDEAS'));
    await tester.pumpAndSettle();
    expect(find.byType(SavedIdeasScreen), findsOneWidget);
    expect(find.text('Idea One'), findsWidgets);
  });

  testWidgets('drawer entry opens the Saved ideas screen', (tester) async {
    tallSurface(tester);
    await savedIdeas.save(sampleIdea('Idea One'));
    await tester.pumpWidget(const OctaveraApp());
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Open navigation menu'));
    await tester.pumpAndSettle();
    expect(find.text('Saved ideas'), findsOneWidget);
    await tester.tap(find.text('Saved ideas'));
    await tester.pumpAndSettle();
    expect(find.byType(SavedIdeasScreen), findsOneWidget);
    expect(find.text('Idea One'), findsWidgets);
  });

  testWidgets('saved ideas screen lists ideas and builds one through the backend', (tester) async {
    tallSurface(tester);
    await savedIdeas.save(sampleIdea('Idea One'));
    Map<String, dynamic>? sentIdea;
    final builds = BackendBuilds(fetcher: (method, url, body) async {
      sentIdea = (body?['idea'] as Map?)?.cast<String, dynamic>();
      return {'id': 'b1', 'stage': 'queued', 'active': true};
    });
    await tester.pumpWidget(testApp(Scaffold(body: SavedIdeasScreen(builds: builds))));
    await tester.pumpAndSettle();
    expect(find.text('Idea One'), findsOneWidget);
    expect(find.text('SAVED IDEAS'), findsOneWidget);

    await tester.tap(find.byKey(const Key('saved-build-Idea One')));
    await tester.pumpAndSettle();
    expect(sentIdea?['name'], 'Idea One');
    expect(find.text('Build started through the backend'), findsOneWidget);
    expect(tabRequest.value, 3); // asked the shell to open the Builds tab
    tabRequest.value = null;
  });

  testWidgets('empty state is honest and delete removes only the saved entry', (tester) async {
    tallSurface(tester);
    await tester.pumpWidget(testApp(const Scaffold(body: SavedIdeasScreen())));
    await tester.pumpAndSettle();
    expect(find.textContaining('No saved ideas yet'), findsOneWidget);

    await savedIdeas.save(sampleIdea('Gone Soon'));
    await tester.pumpAndSettle();
    expect(find.text('Gone Soon'), findsOneWidget);
    await tester.tap(find.byKey(const Key('saved-delete-Gone Soon')));
    await tester.pumpAndSettle();
    expect(find.text('Gone Soon'), findsNothing);
    expect(find.textContaining('No saved ideas yet'), findsOneWidget);
  });
}
