import 'dart:convert';

import 'package:flutter/material.dart';

import '../l10n.dart';
import '../services/backend_builds.dart';
import '../theme.dart';
import '../widgets/spec_components.dart';
import 'builds_screen.dart' show MainTabs;

const appsAsset = 'assets/data/apps_result.json';

/// Apps tab: My Applications, Version History and Downloads. Clean version:
/// no saved demo runs; each tab shows an honest empty state until the user
/// builds real apps.
class AppsScreen extends StatefulWidget {
  const AppsScreen({super.key, this.initialTab = 0, this.json});

  /// Test/golden hook: which tab to open on (0 apps, 1 versions, 2 downloads).
  final int initialTab;
  final String? json;

  @override
  State<AppsScreen> createState() => _AppsScreenState();
}

class _AppsScreenState extends State<AppsScreen> {
  late int _tab = widget.initialTab;
  late final Future<Map<String, dynamic>> _future = _load();
  final Set<String> _removed = {};

  Future<Map<String, dynamic>> _load() async {
    // An injected payload (tests) wins. Otherwise the apps, versions and
    // downloads come from the real builds the backend stored.
    if (widget.json != null) return jsonDecode(widget.json!) as Map<String, dynamic>;
    if (!backendScreensLive) return const <String, dynamic>{};
    try {
      final client = BackendBuilds();
      final builds = [for (final b in ((await client.list())['builds'] as List? ?? const [])) if (b is Map<String, dynamic>) b];
      var ideas = <Map<String, dynamic>>[];
      try {
        ideas = [for (final r in ((await client.ideas())['results'] as List? ?? const [])) if (r is Map<String, dynamic> && r['idea'] is Map) (r['idea'] as Map).cast<String, dynamic>()];
      } catch (_) {
        // Descriptions are a bonus; the app list does not depend on them.
      }
      return appsFromBuilds(builds, ideas);
    } catch (_) {
      return const <String, dynamic>{};
    }
  }

  /// Turns the backend build list (newest first) into the shape the three tabs
  /// draw. Only builds that finished are apps and downloads; every build,
  /// including failed ones, is a row in Versions. Nothing here is invented:
  /// a size the backend does not report stays 0 and the row says "unknown".
  static Map<String, dynamic> appsFromBuilds(List<Map<String, dynamic>> builds, List<Map<String, dynamic>> ideas) {
    if (builds.isEmpty) return const <String, dynamic>{};
    final oldestFirst = builds.reversed.toList();
    final perApp = <String, int>{};
    final versions = <Map<String, dynamic>>[];
    for (final b in oldestFirst) {
      final name = (b['idea_name'] ?? '') as String;
      final n = (perApp[name] ?? 0) + 1;
      perApp[name] = n;
      versions.add({
        'app': name,
        'version': '$n',
        'parent': n > 1 ? '${n - 1}' : null,
        'note': '${b['stage'] ?? ''}${(b['detail'] ?? '') != '' ? ': ${b['detail']}' : ''}',
      });
    }
    final apps = <Map<String, dynamic>>[];
    final downloads = <Map<String, dynamic>>[];
    final seen = <String>{};
    for (final b in builds) {
      if (b['stage'] != 'done') continue;
      final name = (b['idea_name'] ?? '') as String;
      final idea = ideas.where((i) => i['name'] == name).toList();
      if (seen.add(name)) {
        apps.add({
          'name': name,
          'package': (b['id'] ?? '') as String,
          'version': '${perApp[name]}',
          'status': 'built',
          'tag': idea.isEmpty ? '' : (idea.first['category'] ?? '') as String,
          'idea': idea.isEmpty ? '' : (idea.first['description'] ?? '') as String,
        });
      }
      downloads.add({
        'name': (b['apk_name'] ?? '$name.apk') as String,
        'app': name,
        'bytes': 0,
        'sha': (b['sha256'] ?? '-') as String,
        'id': b['id'],
      });
    }
    return {
      'source': 'Real builds stored on the backend.',
      'live': true,
      'apps': apps,
      'versions': versions.reversed.toList(),
      'downloads': downloads,
    };
  }

  Widget _empty(String msg) => ListView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 24),
            child: Text(msg, style: const TextStyle(color: AppColors.textSecondary, height: 1.5)),
          ),
        ],
      );

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
          child: PageHeader(title: s.navApps, subtitle: s.appsSub),
        ),
        const SizedBox(height: 16),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: MainTabs(
            labels: [s.tabApps, s.tabVersions, s.tabDownloads],
            index: _tab,
            onTap: (i) => setState(() => _tab = i),
          ),
        ),
        const SizedBox(height: 16),
        Expanded(
          child: FutureBuilder<Map<String, dynamic>>(
            future: _future,
            builder: (context, snap) {
              final d = snap.data;
              if (d == null) return const Center(child: CircularProgressIndicator());
              return switch (_tab) {
                0 => _apps(s, d),
                1 => _versions(s, d),
                _ => _downloads(s, d),
              };
            },
          ),
        ),
      ],
    );
  }

  Widget _apps(S s, Map<String, dynamic> d) {
    if (d.isEmpty) return _empty(s.appsEmpty);
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
      children: [
        for (final a in (d['apps'] as List).cast<Map<String, dynamic>>()) ...[
          ProjectCard(
            name: a['name'] as String,
            category: [if ((a['tag'] as String).isNotEmpty) s.tagLabel(a['tag'] as String), a['package'] as String].join(' · '),
            versionLabel: s.versionLabel,
            version: s.digitsText(a['version'] as String),
            statusKey: 'ok',
            statusText: s.projBuilt,
          ),
          const SizedBox(height: 12),
        ],
        const SizedBox(height: 4),
        Text(d['source'] as String, style: mono(11, color: AppColors.labelMuted)),
      ],
    );
  }

  Widget _versions(S s, Map<String, dynamic> d) {
    if (d.isEmpty) return _empty(s.versionsEmpty);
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
          child: Column(children: [
            for (final v in (d['versions'] as List).cast<Map<String, dynamic>>())
              Padding(
                padding: const EdgeInsets.only(bottom: 14),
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
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(v['app'] as String, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
                      const SizedBox(height: 2),
                      Text(v['note'] as String, style: const TextStyle(fontSize: 12, color: AppColors.textSecondary, height: 1.35)),
                      if (v['parent'] != null) ...[
                        const SizedBox(height: 2),
                        Text('${s.parentLabel}: v${s.digitsText(v['parent'] as String)}',
                            style: mono(10, color: AppColors.labelMuted)),
                      ],
                    ]),
                  ),
                ]),
              ),
          ]),
        ),
        const SizedBox(height: 16),
        Text(d['source'] as String, style: mono(11, color: AppColors.labelMuted)),
      ],
    );
  }

  void _showIdea(S s, Map<String, dynamic> d, String appName) {
    final app = (d['apps'] as List).cast<Map<String, dynamic>>().firstWhere((a) => a['name'] == appName);
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: AppColors.surface,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (context) => Padding(
        padding: const EdgeInsets.all(20),
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(app['name'] as String, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
          const SizedBox(height: 4),
          Text('${s.tagLabel(app['tag'] as String)} · ${app['package'] as String} · ${s.versionLabel} ${s.digitsText(app['version'] as String)}',
              style: mono(11, color: AppColors.labelMuted)),
          const SizedBox(height: 14),
          Text(s.ideaLabel, style: mono(11, color: AppColors.copper).copyWith(letterSpacing: s.isAr ? 0 : 1.0)),
          const SizedBox(height: 8),
          Text(app['idea'] as String, style: const TextStyle(fontSize: 14, height: 1.45)),
          const SizedBox(height: 16),
        ]),
      ),
    );
  }

  Widget _downloads(S s, Map<String, dynamic> d) {
    if (d.isEmpty) return _empty(s.downloadsEmpty);
    String fmtBytes(int b) {
      if (b == 0) return s.noSizeKnown;
      final mb = b / (1024 * 1024);
      return '${s.digitsText(mb.toStringAsFixed(1))} ${s.kb} · ${s.digitsText(b.toString())} ${s.isAr ? 'بايت' : 'bytes'}';
    }

    final files = (d['downloads'] as List).cast<Map<String, dynamic>>().where((f) => !_removed.contains(f['name'])).toList();
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
      children: [
        for (final f in files) ...[
          _DownloadRow(
            name: f['name'] as String,
            meta: fmtBytes(f['bytes'] as int),
            sha: 'SHA-256 ${f['sha'] as String}',
            signText: s.signDebug,
            onDownload: () async {
              final id = f['id'];
              if (id is! String) {
                ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.downloadsNeedBackend)));
                return;
              }
              var ok = false;
              try {
                ok = await urlOpener(BackendBuilds().apkUrl(id));
              } catch (_) {
                ok = false;
              }
              if (!ok && mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.buildOpenFailed)));
            },
            onDetails: () => _showIdea(s, d, f['app'] as String),
            onDelete: () {
              setState(() => _removed.add(f['name'] as String));
              ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.deletedFromList)));
            },
          ),
          const SizedBox(height: 12),
        ],
        const SizedBox(height: 4),
        if (d['live'] != true) Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: AppColors.degraded.withValues(alpha: 0.10),
            border: Border.all(color: AppColors.degraded.withValues(alpha: 0.45)),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Text(s.downloadsNeedBackend, style: mono(12, color: AppColors.degraded).copyWith(letterSpacing: s.isAr ? 0 : 0.4)),
        ),
        const SizedBox(height: 16),
        Text(d['source'] as String, style: mono(11, color: AppColors.labelMuted)),
      ],
    );
  }
}

/// Downloads row with the three plain-icon actions the owner approved:
/// download, details (i), then delete (red x) last in the stack.
class _DownloadRow extends StatelessWidget {
  const _DownloadRow({
    required this.name,
    required this.meta,
    required this.sha,
    required this.signText,
    required this.onDownload,
    required this.onDetails,
    required this.onDelete,
  });
  final String name;
  final String meta;
  final String sha;
  final String signText;
  final VoidCallback onDownload;
  final VoidCallback onDetails;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppColors.border),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: AppColors.copper.withValues(alpha: 0.14),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.copper.withValues(alpha: 0.4)),
              ),
              child: const Icon(Icons.android, color: AppColors.copper),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(name, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
                const SizedBox(height: 4),
                Text(meta, style: mono(11, color: AppColors.textSecondary)),
                const SizedBox(height: 4),
                Text(sha, style: mono(10, color: AppColors.labelMuted), maxLines: 1, overflow: TextOverflow.ellipsis),
                const SizedBox(height: 6),
                Text(signText, style: const TextStyle(fontSize: 12, color: AppColors.degraded)),
              ]),
            ),
            Column(children: [
              _plainIcon(Icons.download_outlined, AppColors.textSecondary, onDownload),
              _plainIcon(Icons.info_outline, AppColors.textSecondary, onDetails),
              _plainIcon(Icons.close, AppColors.failed, onDelete),
            ]),
          ],
        ),
      );

  Widget _plainIcon(IconData icon, Color color, VoidCallback onTap) => IconButton(
        onPressed: onTap,
        icon: Icon(icon, color: color, size: 22),
        visualDensity: VisualDensity.compact,
        constraints: const BoxConstraints(minWidth: 40, minHeight: 40),
        padding: EdgeInsets.zero,
      );
}
