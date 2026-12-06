import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';

import '../l10n.dart';
import '../services/backend_builds.dart';
import '../theme.dart';
import '../widgets/gradient_button.dart';
import '../widgets/section_header.dart';
import '../widgets/spec_components.dart';

const planAsset = 'assets/data/plan_result.json';
const buildAsset = 'assets/data/build_result.json';

/// Builds tab: three sections in the DESIGN_SPEC style. Clean version: no
/// saved demo runs; Planning/Progress show honest empty states until real
/// projects exist, and Builder shows the live build card when a real build
/// is running. Build execution runs on GitHub Actions via the backend.
class BuildsScreen extends StatefulWidget {
  const BuildsScreen({super.key, this.initialTab = 0, this.initialProgressTab = 0, this.planJson, this.buildJson, this.builds, this.pollInterval = const Duration(seconds: 20)});

  /// Test/golden hook: which main tab to open on (0 planning, 1 builder, 2 progress).
  final int initialTab;

  /// Test/golden hook: which progress sub-tab to open on (0 log, 1 history).
  final int initialProgressTab;
  final String? planJson;
  final String? buildJson;

  /// Live Start build client (M8 step d). Null means no live card is fetched
  /// (used by goldens of the saved-run sections).
  final BackendBuilds? builds;

  /// How often the live build card polls while a build is active.
  final Duration pollInterval;

  @override
  State<BuildsScreen> createState() => _BuildsScreenState();
}

class _BuildsScreenState extends State<BuildsScreen> with WidgetsBindingObserver {
  late int _tab = widget.initialTab;
  late int _progressTab = widget.initialProgressTab;
  late final Future<Map<String, dynamic>> _planFuture = _plan();
  late final Future<Map<String, dynamic>> _buildFuture = _build();

  Map<String, dynamic>? _live;
  List<Map<String, dynamic>> _history = const [];
  Timer? _poll;
  bool _startingSaved = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    BuildsEvents.version.addListener(_onBuildsEvent);
    _refreshLive();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _refreshLive();
  }

  void _onBuildsEvent() {
    if (!mounted) return;
    if (BuildsEvents.startedNew) {
      BuildsEvents.startedNew = false;
      // Reset the stale card immediately: a new build was just started, so the
      // old done/failed card must not pretend to be this run.
      setState(() {
        _tab = 1; // take the user to the Builder section: waiting, building, progress
        _live = {
          'stage': 'queued',
          'idea': {'name': BuildsEvents.lastIdeaName},
          'active': true,
        };
      });
    }
    _refreshLive();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    BuildsEvents.version.removeListener(_onBuildsEvent);
    _poll?.cancel();
    super.dispose();
  }

  static bool _active(Map<String, dynamic> st) =>
      st['stage'] == 'queued' || st['stage'] == 'generating' || st['stage'] == 'building';

  Future<void> _refreshLive() async {
    final builds = widget.builds;
    if (builds == null) return;
    try {
      final st = await builds.latest();
      if (!mounted) return;
      setState(() => _live = st);
      builds.list().then((d) {
        if (!mounted) return;
        setState(() => _history = [for (final b in (d['builds'] as List? ?? const [])) if (b is Map<String, dynamic>) b]);
      }).catchError((Object _) {});
      _poll?.cancel();
      if (_active(st)) {
        _poll = Timer(widget.pollInterval, _pollLive);
      }
    } catch (_) {
      // 404 = no builds yet, 503 = token not set, anything else = backend
      // unreachable. The live card is opportunistic: stay quiet and let the
      // saved-run card below stay the honest content.
    }
  }

  Future<void> _pollLive() async {
    final builds = widget.builds;
    final live = _live;
    if (builds == null || live == null) return;
    try {
      final st = await builds.status(live['id'] as String);
      if (!mounted) return;
      setState(() => _live = st);
      if (_active(st)) {
        _poll = Timer(widget.pollInterval, _pollLive);
      }
    } catch (_) {
      // One failed poll is not a failed build; try again on the next tick.
      _poll = Timer(widget.pollInterval, _pollLive);
    }
  }

  /// Start build for the saved run's app: its idea file lives in scripts/
  /// (idea_focussprints.json for "Focus Sprints"). Same backend call and the
  /// same honest errors as the Generate screen's live cards.
  Future<void> _startSavedBuild(S s, String appName) async {
    final builds = widget.builds;
    if (builds == null) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.builderNeedBackend)));
      return;
    }
    if (_startingSaved) return;
    setState(() => _startingSaved = true);
    final ideaFile = 'idea_${appName.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]'), '')}.json';
    try {
      await builds.startFromFile(ideaFile);
      BuildsEvents.buildStarted(appName);
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.buildStartQueued)));
      await _refreshLive();
    } on BuildException catch (e) {
      if (mounted) {
        final msg = e.notConfigured
            ? s.buildStartNoToken
            : e.busy
                ? s.buildStartBusy
                : '${s.buildStartFailed}: ${e.detail}';
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
      }
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('${s.buildStartFailed}: $e')));
    } finally {
      if (mounted) setState(() => _startingSaved = false);
    }
  }

  /// Opens the finished APK in the phone's browser to download it.
  Future<void> _openApk(S s) async {
    final live = _live;
    final builds = widget.builds;
    if (live == null || builds == null) return;
    var ok = false;
    try {
      ok = await urlOpener(builds.apkUrl(live['id'] as String));
    } catch (_) {
      ok = false;
    }
    if (!ok && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.buildOpenFailed)));
    }
  }

  /// The Progress tab's data, built from the real latest build and the stored
  /// build list. Empty when there is no build at all. Never invents a step:
  /// only generate, build and package are shown, from the backend stage.
  Map<String, dynamic> _liveProgress() {
    final live = _live;
    if (live == null) return const <String, dynamic>{};
    final stage = live['stage'] as String? ?? '';
    final name = (live['idea_name'] ?? (live['idea'] is Map ? (live['idea'] as Map)['name'] : null) ?? '') as String;
    String state(String key) {
      const order = ['generate', 'build', 'package'];
      final i = order.indexOf(key);
      switch (stage) {
        case 'queued':
          return 'waiting';
        case 'generating':
          return i == 0 ? 'running' : 'waiting';
        case 'building':
          return i == 0 ? 'done' : (i == 1 ? 'running' : 'waiting');
        case 'done':
          return 'done';
        default:
          return 'waiting';
      }
    }

    final stages = stage == 'failed'
        ? <Map<String, dynamic>>[]
        : <Map<String, dynamic>>[for (final k in ['generate', 'build', 'package']) {'key': k, 'state': state(k)}];
    final log = <String>[
      'build: $name',
      'stage: $stage',
      if ((live['detail'] ?? '') != '') 'detail: ${live['detail']}',
      if ((live['run_url'] ?? '') != '') 'run: ${live['run_url']}',
      if ((live['sha256'] ?? '') != '') 'sha256: ${live['sha256']}',
    ];
    final hist = _history.reversed.toList(); // oldest first; the screen reverses it
    return {
      'stages': stages,
      'log': log,
      'versions': [
        for (var i = 0; i < hist.length; i++)
          {'version': '${i + 1}', 'note': '${hist[i]['idea_name'] ?? ''}: ${hist[i]['stage'] ?? ''}'},
      ],
      'source': 'Real builds from the backend (GitHub Actions).',
    };
  }

  Future<Map<String, dynamic>> _plan() async {
    // Clean version: no bundled saved plan. Injected payloads (tests) only.
    if (widget.planJson == null) return const <String, dynamic>{};
    return jsonDecode(widget.planJson!) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> _build() async {
    // Clean version: no bundled saved build run. Injected payloads only.
    if (widget.buildJson == null) return const <String, dynamic>{};
    return jsonDecode(widget.buildJson!) as Map<String, dynamic>;
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    // The app shell supplies GlowBackground and SafeArea (same as the other
    // tab screens); standalone tests wrap it the same way.
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
          child: PageHeader(title: s.navBuilds, subtitle: s.buildsSub),
        ),
        const SizedBox(height: 16),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: MainTabs(
            labels: [s.tabPlanning, s.tabBuilder, s.tabProgress],
            index: _tab,
            onTap: (i) => setState(() => _tab = i),
          ),
        ),
        const SizedBox(height: 16),
        Expanded(
          child: switch (_tab) {
            0 => _planning(s),
            1 => _builder(s),
            _ => _progress(s),
          },
        ),
      ],
    );
  }

  Widget _emptyTab(String msg) => ListView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
        children: [_emptyNote(msg)],
      );

  Widget _emptyNote(String msg) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 24),
        child: Text(msg, style: const TextStyle(color: AppColors.textSecondary, height: 1.5)),
      );

  Widget _planning(S s) {
    return FutureBuilder<Map<String, dynamic>>(
      future: _planFuture,
      builder: (context, snap) {
        final p = snap.data;
        if (p == null) return const Center(child: CircularProgressIndicator());
        if (p.isEmpty) return _emptyTab(s.planEmpty);
        final arch = p['architecture'] as Map<String, dynamic>;
        return ListView(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
          children: [
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(p['name'] as String, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                const SizedBox(height: 8),
                Text(p['summary'] as String, style: const TextStyle(color: AppColors.textSecondary, height: 1.4)),
              ]),
            ),
            const SizedBox(height: 20),
            SectionHeader(numeral: 'I.', label: s.planGoals),
            const SizedBox(height: 12),
            _bulletCard([for (final g in p['goals'] as List) g as String], Icons.check_circle_outline, AppColors.ok),
            const SizedBox(height: 16),
            SectionHeader(numeral: 'II.', label: s.planNonGoals),
            const SizedBox(height: 12),
            _bulletCard([for (final g in p['non_goals'] as List) g as String], Icons.block, AppColors.degraded),
            const SizedBox(height: 16),
            SectionHeader(numeral: 'III.', label: s.planStories),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(children: [
                for (final st in (p['stories'] as List).cast<Map<String, dynamic>>())
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        decoration: BoxDecoration(
                          color: AppColors.copper.withValues(alpha: 0.14),
                          border: Border.all(color: AppColors.copper.withValues(alpha: 0.4)),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Text(st['id'] as String, style: mono(11, color: AppColors.copper)),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text(st['i_want'] as String, style: const TextStyle(fontSize: 14, height: 1.35)),
                          const SizedBox(height: 2),
                          Text(st['so_that'] as String, style: const TextStyle(fontSize: 12, color: AppColors.textSecondary, height: 1.35)),
                        ]),
                      ),
                    ]),
                  ),
              ]),
            ),
            const SizedBox(height: 16),
            SectionHeader(numeral: 'IV.', label: s.planScreens),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(children: [
                for (final sc in (p['screens'] as List).cast<Map<String, dynamic>>())
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      const Padding(
                        padding: EdgeInsets.only(top: 2),
                        child: Icon(Icons.smartphone_outlined, size: 18, color: AppColors.copper),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text(sc['name'] as String, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
                          const SizedBox(height: 2),
                          Text(sc['purpose'] as String, style: const TextStyle(fontSize: 12, color: AppColors.textSecondary, height: 1.35)),
                        ]),
                      ),
                    ]),
                  ),
              ]),
            ),
            const SizedBox(height: 16),
            SectionHeader(numeral: 'V.', label: s.planArch),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(children: [
                _archRow(s.archState, arch['state'] as String),
                _archRow(s.archStorage, arch['storage'] as String),
                _archRow(s.archModels, (arch['models'] as List).join(', ')),
                _archRow(s.archDeps, (arch['deps'] as List).join(', ')),
                _archRow(s.archNotes, arch['notes'] as String, last: true),
              ]),
            ),
            const SizedBox(height: 16),
            SectionHeader(numeral: 'VI.', label: s.repairRoundsLabel),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(children: [
                for (final r in (p['repair_rounds'] as List).cast<Map<String, dynamic>>())
                  Builder(builder: (context) {
                    final errs = (r['error_files'] as Map<String, dynamic>).values.fold<int>(0, (a, b) => a + (b as int));
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Row(children: [
                        Icon(errs == 0 ? Icons.check_circle_outline : Icons.build_circle_outlined,
                            size: 16, color: errs == 0 ? AppColors.ok : AppColors.degraded),
                        const SizedBox(width: 8),
                        Text(s.repairRoundLine(r['round'] as int, errs), style: mono(12, color: AppColors.textSecondary)),
                      ]),
                    );
                  }),
              ]),
            ),
            const SizedBox(height: 16),
            Text(p['source'] as String, style: mono(11, color: AppColors.labelMuted)),
          ],
        );
      },
    );
  }

  Widget _bulletCard(List<String> items, IconData icon, Color color) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(children: [
        for (final g in items)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Padding(padding: const EdgeInsets.only(top: 1), child: Icon(icon, size: 16, color: color)),
              const SizedBox(width: 8),
              Expanded(child: Text(g, style: const TextStyle(fontSize: 14, height: 1.35))),
            ]),
          ),
      ]),
    );
  }

  Widget _archRow(String label, String value, {bool last = false}) {
    return Padding(
      padding: EdgeInsets.only(bottom: last ? 0 : 10),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        SizedBox(width: 96, child: Text(label, style: mono(11, color: AppColors.labelMuted))),
        Expanded(child: Text(value, style: const TextStyle(fontSize: 13, height: 1.35))),
      ]),
    );
  }

  Widget _builder(S s) {
    return FutureBuilder<Map<String, dynamic>>(
      future: _buildFuture,
      builder: (context, snap) {
        final b = snap.data;
        if (b == null) return const Center(child: CircularProgressIndicator());
        if (b.isEmpty) {
          return ListView(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
            children: [
              if (_live != null) ...[
                _liveBuildCard(s, _live!),
                const SizedBox(height: 16),
              ],
              _emptyNote((_live != null && _active(_live!)) ? s.builderWaiting : s.builderEmpty),
            ],
          );
        }
        final apkLine = (b['log'] as List).firstWhere((l) => (l as String).startsWith('apk:')) as String;
        final signLine = (b['log'] as List).firstWhere((l) => (l as String).startsWith('signing:')) as String;
        // "apk: app-release.apk 49,163,898 bytes, SHA-256 3a465777...265531b"
        final apkParts = apkLine.substring(5);
        final sha = apkParts.split('SHA-256 ').last;
        final nameAndSize = apkParts.split(', SHA-256').first;
        final name = nameAndSize.split(' ').first;
        final size = nameAndSize.substring(name.length).trim();
        return ListView(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
          children: [
            if (_live != null) ...[
              _liveBuildCard(s, _live!),
              const SizedBox(height: 16),
            ],
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(s.builderHead, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                const SizedBox(height: 4),
                Text(s.builderSub, style: const TextStyle(fontSize: 13, color: AppColors.textSecondary, height: 1.35)),
                const SizedBox(height: 12),
                Row(children: [
                  Expanded(child: Text(b['app'] as String, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
                  ),
                  Text('${s.runIdLabel} ${s.digitsText(b['run'] as String)}', style: mono(11, color: AppColors.labelMuted)),
                ]),
              ]),
            ),
            const SizedBox(height: 12),
            ArtifactRow(
              icon: Icons.android,
              name: name,
              meta: size,
              sha: 'SHA-256 $sha',
              signText: signLine.substring(9) == 'Flutter debug key' ? s.signDebug : signLine.substring(9),
            ),
            const SizedBox(height: 20),
            GradientButton(
              label: s.builderStart,
              icon: _startingSaved ? Icons.hourglass_top : Icons.rocket_launch_outlined,
              onPressed: _startingSaved ? () {} : () => _startSavedBuild(s, b['app'] as String),
            ),
            const SizedBox(height: 16),
            Text(b['source'] as String, style: mono(11, color: AppColors.labelMuted)),
          ],
        );
      },
    );
  }

  /// Live build card (M8 step d): shows the latest real build started from
  /// the app. Four plain stages; failed names the failing step; done offers
  /// the APK download link (copied to the clipboard, opened in a browser).
  Widget _liveBuildCard(S s, Map<String, dynamic> st) {
    final stage = st['stage'] as String;
    final ideaName = ((st['idea'] as Map?)?['name'] as String?) ?? '';
    final done = stage == 'done';
    final failed = stage == 'failed';
    final accent = failed ? AppColors.failed : done ? AppColors.ok : AppColors.copper;
    const stages = ['queued', 'generating', 'building', 'done'];
    final current = stages.indexOf(stage);
    return Container(
      key: const Key('live-build-card'),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: accent.withValues(alpha: 0.55)),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(s.liveBuildHead, style: mono(12, color: accent).copyWith(letterSpacing: s.isAr ? 0 : 0.4))),
          Text(s.buildStageLabel(stage), style: mono(12, color: accent)),
        ]),
        if (ideaName.isNotEmpty) ...[
          const SizedBox(height: 8),
          Text('${s.buildIdeaLabel}: $ideaName', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
        ],
        const SizedBox(height: 12),
        Row(children: [
          for (var i = 0; i < stages.length; i++) ...[
            if (i > 0) const SizedBox(width: 6),
            Expanded(
              child: Container(
                padding: const EdgeInsets.symmetric(vertical: 6),
                decoration: BoxDecoration(
                  color: (failed ? i < 0 : i <= current) ? accent.withValues(alpha: 0.16) : Colors.transparent,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: i <= current && !failed ? accent : AppColors.border),
                ),
                child: Text(
                  s.buildStageLabel(stages[i]),
                  textAlign: TextAlign.center,
                  style: mono(10, color: i <= current ? accent : AppColors.decorativeMuted),
                ),
              ),
            ),
          ],
        ]),
        if (failed) ...[
          const SizedBox(height: 10),
          Text('${s.buildFailedAt} ${st['failed_step'] ?? s.buildStageLabel(stage)}',
              style: const TextStyle(color: AppColors.failed, fontSize: 13, height: 1.35)),
        ],
        if (done) ...[
          const SizedBox(height: 12),
          GradientButton(
            key: const Key('download-apk'),
            onPressed: () => _openApk(s),
            icon: Icons.download,
            label: s.buildDownloadApk,
          ),
        ],
        if (_active(st)) ...[
          const SizedBox(height: 10),
          Text(s.buildPollingHint, style: mono(11, color: AppColors.labelMuted)),
        ],
      ]),
    );
  }

  Widget _progress(S s) {
    return FutureBuilder<Map<String, dynamic>>(
      future: _buildFuture,
      builder: (context, snap) {
        var b = snap.data;
        if (b == null) return const Center(child: CircularProgressIndicator());
        if (widget.buildJson == null) b = _liveProgress();
        if (b.isEmpty) return _emptyTab((_live != null && _active(_live!)) ? s.progressWaiting : s.progressEmpty);
        final stepLabels = {
          'plan': s.stepPlan,
          'generate': s.stepGenerate,
          'analyze': s.stepAnalyze,
          'test': s.stepTest,
          'build': s.stepBuild,
          'package': s.stepPackage,
        };
        final stages = (b['stages'] as List).cast<Map<String, dynamic>>();
        final doneCount = stages.where((st) => st['state'] == 'done').length;
        return ListView(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
          children: [
            BuildStepper(steps: [
              for (final st in stages)
                (
                  stepLabels[st['key']] ?? st['key'] as String,
                  st['state'] == 'done'
                      ? BuildStepState.done
                      : st['state'] == 'failed'
                          ? BuildStepState.failed
                          : BuildStepState.active,
                  st['state'] == 'done' ? s.doneLabel : st['state'] as String,
                ),
            ]),
            const SizedBox(height: 16),
            GradientBar(fraction: stages.isEmpty ? 0 : doneCount / stages.length),
            const SizedBox(height: 20),
            MainTabs(
              labels: [s.tabLog, s.tabHistory],
              index: _progressTab,
              onTap: (i) => setState(() => _progressTab = i),
            ),
            const SizedBox(height: 12),
            if (_progressTab == 0)
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: AppColors.border),
                ),
                child: Directionality(
                  textDirection: TextDirection.ltr,
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    for (final line in b['log'] as List)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: Text(line as String, style: mono(11, color: AppColors.textSecondary).copyWith(height: 1.4)),
                      ),
                  ]),
                ),
              )
            else ...[
              SectionHeader(numeral: '', label: s.versionsLabel),
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: AppColors.border),
                ),
                child: Column(children: [
                  for (final v in (b['versions'] as List).cast<Map<String, dynamic>>().reversed)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                          decoration: BoxDecoration(
                            color: AppColors.copper.withValues(alpha: 0.14),
                            border: Border.all(color: AppColors.copper.withValues(alpha: 0.4)),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Text('v${s.digitsText(v['version'] as String)}', style: mono(11, color: AppColors.copper)),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(v['note'] as String, style: const TextStyle(fontSize: 13, color: AppColors.textSecondary, height: 1.35)),
                        ),
                      ]),
                    ),
                ]),
              ),
            ],
            const SizedBox(height: 16),
            Text(b['source'] as String, style: mono(11, color: AppColors.labelMuted)),
          ],
        );
      },
    );
  }
}

/// Tappable segment control in the SegmentTabs visual style (SegmentTabs
/// itself is display-only, so tab screens use this tappable variant).
class MainTabs extends StatelessWidget {
  const MainTabs({super.key, required this.labels, required this.index, required this.onTap});
  final List<String> labels;
  final int index;
  final ValueChanged<int> onTap;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(4),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppColors.border),
        ),
        child: Row(children: [
          for (var i = 0; i < labels.length; i++)
            Expanded(
              child: GestureDetector(
                behavior: HitTestBehavior.opaque,
                onTap: () => onTap(i),
                child: Container(
                  height: 48,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: i == index ? AppColors.surfaceRaised : Colors.transparent,
                    borderRadius: BorderRadius.circular(12),
                    border: i == index ? Border.all(color: AppColors.border) : null,
                  ),
                  child: Text(
                    labels[i],
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: i == index ? AppColors.copper : AppColors.textSecondary),
                  ),
                ),
              ),
            ),
        ]),
      );
}
