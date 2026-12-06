import 'package:flutter/material.dart';
import 'widgets/spec_components.dart';
import 'screens/ideas_screen.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'data/sample_data.dart';
import 'l10n.dart';
import 'screens/apps_screen.dart';
import 'screens/builds_screen.dart';
import 'screens/dashboard_screen.dart';
import 'screens/gallery_screen.dart';
import 'screens/generate_screen.dart';
import 'screens/research_screen.dart';
import 'screens/saved_ideas_screen.dart';
import 'screens/managers_screen.dart';
import 'screens/score_detail_screen.dart';
import 'screens/system_screens.dart';
import 'config.dart';
import 'services/backend_builds.dart';
import 'services/saved_ideas.dart';
import 'theme.dart';

/// UI language, switchable from the drawer. Arabic by default (owner is an
/// Arabic speaker); full RTL comes from the locale automatically.
final localeNotifier = ValueNotifier<Locale>(const Locale('ar'));

/// Release builds paint a bare grey box when a widget throws while building.
/// Show a readable message instead (both languages, no locale needed), so a
/// bad response can never leave a silent blank screen again.
Widget readableErrorBuilder(FlutterErrorDetails details) => Material(
      color: const Color(0xFF1A0F14),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Directionality(
          textDirection: TextDirection.ltr,
          child: Text(
            'Something went wrong while showing this screen. Go back and try again.\n'
            'حدث خطأ أثناء عرض هذه الشاشة. ارجع وحاول مرة أخرى.\n\n'
            '${details.exceptionAsString()}',
            style: const TextStyle(color: Color(0xFFF2ECE6), fontSize: 13, height: 1.4),
          ),
        ),
      ),
    );

void main() {
  ErrorWidget.builder = readableErrorBuilder;
  savedIdeas.load(); // fire and forget: restores the user's saved ideas
  runApp(const OctaveraApp());
}

class OctaveraApp extends StatelessWidget {
  const OctaveraApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<Locale>(
      valueListenable: localeNotifier,
      builder: (context, locale, _) => MaterialApp(
        title: 'Octavera',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.dark(),
        locale: locale,
        supportedLocales: S.supportedLocales,
        localizationsDelegates: const [
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        home: const HomeShell(),
      ),
    );
  }
}

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;

  @override
  void initState() {
    super.initState();
    tabRequest.addListener(_onTabRequest);
  }

  @override
  void dispose() {
    tabRequest.removeListener(_onTabRequest);
    super.dispose();
  }

  void _onTabRequest() {
    final v = tabRequest.value;
    if (v != null && mounted) {
      setState(() => _index = v);
      tabRequest.value = null;
    }
  }

  void _openIdea(BuildContext context, SampleIdea idea) {
    Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => ScoreDetailScreen(idea: idea)));
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    final pages = <Widget>[
      DashboardScreen(
        onOpenIdea: (idea) => _openIdea(context, idea),
        onSampleReport: () => _openIdea(context, sampleIdeas.first),
      ),
      const IdeasScreen(),
      const ManagersScreen(),
      BuildsScreen(builds: BackendBuilds()),
      const AppsScreen(),
    ];
    return Scaffold(
      extendBodyBehindAppBar: true,
      appBar: AppBar(backgroundColor: Colors.transparent, scrolledUnderElevation: 0, toolbarHeight: 44),
      drawer: const AppDrawer(),
      body: GlowBackground(child: SafeArea(child: IndexedStack(index: _index, children: pages))),
      bottomNavigationBar: AppNavBar(
        index: _index,
        onTap: (i) {
          setState(() => _index = i);
          // The IndexedStack keeps BuildsScreen alive, so its live card never
          // re-fetches on its own; ask for a fresh read when the tab opens.
          if (i == 3) BuildsEvents.refreshRequested();
        },
        labels: [s.navHome, s.navIdeas, s.navManagers, s.navBuilds, s.navApps],
        icons: const [Icons.home_outlined, Icons.lightbulb_outline, Icons.groups_outlined, Icons.build_outlined, Icons.apps_outlined],
      ),
    );
  }
}

class AppDrawer extends StatelessWidget {
  const AppDrawer({super.key});

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Drawer(
      child: ListView(
        padding: EdgeInsets.zero,
        children: [
          DrawerHeader(
            decoration: const BoxDecoration(border: Border(bottom: BorderSide(color: AppColors.border))),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                Text(s.appTitle, style: Theme.of(context).textTheme.headlineLarge),
                const SizedBox(height: 6),
                Text('v$kAppVersion', style: mono(12, color: AppColors.textSecondary)),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 4),
            child: Text(s.drawerLanguage, style: mono(11, color: AppColors.labelMuted)),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: ValueListenableBuilder<Locale>(
              valueListenable: localeNotifier,
              builder: (context, locale, _) => Wrap(
                spacing: 8,
                children: [
                  ChoiceChip(
                    label: const Text('العربية'),
                    selected: locale.languageCode == 'ar',
                    onSelected: (_) => localeNotifier.value = const Locale('ar'),
                  ),
                  ChoiceChip(
                    label: const Text('English'),
                    selected: locale.languageCode == 'en',
                    onSelected: (_) => localeNotifier.value = const Locale('en'),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 8),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.palette_outlined),
            title: Text(s.drawerGallery),
            onTap: () {
              Navigator.of(context).pop();
              Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const GalleryScreen()));
            },
          ),
          ListTile(
            leading: const Icon(Icons.bookmark_border),
            title: Text(s.drawerSavedIdeas),
            onTap: () {
              Navigator.of(context).pop();
              Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const SavedIdeasScreen()));
            },
          ),
          ListTile(
            leading: const Icon(Icons.auto_awesome),
            title: Text(s.isAr ? 'توليد الأفكار' : 'Generate ideas'),
            onTap: () {
              Navigator.of(context).pop();
              Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const GenerateScreen()));
            },
          ),
          ListTile(
            leading: const Icon(Icons.travel_explore_outlined),
            title: Text(s.isAr ? 'مصادر البحث' : 'Research sources'),
            onTap: () {
              Navigator.of(context).pop();
              Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const ResearchScreen()));
            },
          ),
          ListTile(
            leading: const Icon(Icons.settings_outlined),
            title: Text(s.drawerSettings),
            onTap: () {
              Navigator.of(context).pop();
              Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const SettingsScreen()));
            },
          ),
          ListTile(
            leading: const Icon(Icons.hub_outlined),
            title: Text(s.drawerProviders),
            onTap: () {
              Navigator.of(context).pop();
              Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const ProvidersScreen()));
            },
          ),
          ListTile(
            leading: const Icon(Icons.receipt_long_outlined),
            title: Text(s.drawerLogs),
            onTap: () {
              Navigator.of(context).pop();
              Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const LogsScreen()));
            },
          ),
        ],
      ),
    );
  }

}
