import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'data/sample_data.dart';
import 'l10n.dart';
import 'screens/dashboard_screen.dart';
import 'screens/gallery_screen.dart';
import 'screens/later_screen.dart';
import 'screens/managers_screen.dart';
import 'screens/score_detail_screen.dart';
import 'theme.dart';

/// UI language, switchable from the drawer. Arabic by default (owner is an
/// Arabic speaker); full RTL comes from the locale automatically.
final localeNotifier = ValueNotifier<Locale>(const Locale('ar'));

void main() => runApp(const OctaveraApp());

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
      LaterScreen(title: s.navIdeas),
      const ManagersScreen(),
      LaterScreen(title: s.navBuilds),
      LaterScreen(title: s.navApps),
    ];
    return Scaffold(
      appBar: AppBar(title: Text(s.appTitle)),
      drawer: const AppDrawer(),
      body: IndexedStack(index: _index, children: pages),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _index,
        onTap: (i) => setState(() => _index = i),
        items: [
          BottomNavigationBarItem(icon: const Icon(Icons.home_outlined), label: s.navHome),
          BottomNavigationBarItem(icon: const Icon(Icons.lightbulb_outline), label: s.navIdeas),
          BottomNavigationBarItem(icon: const Icon(Icons.groups_outlined), label: s.navManagers),
          BottomNavigationBarItem(icon: const Icon(Icons.build_outlined), label: s.navBuilds),
          BottomNavigationBarItem(icon: const Icon(Icons.apps_outlined), label: s.navApps),
        ],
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
                Text('v0.1.0 · Milestone 1', style: mono(12, color: AppColors.textSecondary)),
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
            leading: const Icon(Icons.settings_outlined),
            title: Text(s.drawerSettings),
            onTap: () => _openLater(context, s.drawerSettings),
          ),
          ListTile(
            leading: const Icon(Icons.hub_outlined),
            title: Text(s.drawerProviders),
            onTap: () => _openLater(context, s.drawerProviders),
          ),
          ListTile(
            leading: const Icon(Icons.receipt_long_outlined),
            title: Text(s.drawerLogs),
            onTap: () => _openLater(context, s.drawerLogs),
          ),
        ],
      ),
    );
  }

  void _openLater(BuildContext context, String title) {
    Navigator.of(context).pop();
    Navigator.of(context).push(
      MaterialPageRoute<void>(builder: (_) => Scaffold(appBar: AppBar(title: Text(title)), body: LaterScreen(title: title))),
    );
  }
}
