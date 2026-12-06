import 'package:flutter/material.dart';

import '../data/sample_data.dart';
import '../data/scoring.dart' as scoring;
import '../services/backend_builds.dart';
import '../services/saved_ideas.dart';
import '../l10n.dart';
import '../theme.dart';
import '../widgets/spec_components.dart';
import 'generate_screen.dart';
import 'saved_ideas_screen.dart';
import '../widgets/section_header.dart';
import '../widgets/status_tile.dart';

/// Screen 1 of 15 (plan sec. 12): 7 stat tiles, primary action, latest ideas.
class DashboardScreen extends StatelessWidget {
  const DashboardScreen({super.key, required this.onOpenIdea, required this.onSampleReport});
  final void Function(SampleIdea idea) onOpenIdea;
  final VoidCallback onSampleReport;

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    // Clean version: the only real count on a fresh install is the user's
    // own saved ideas (on-device store). No invented numbers.
    final tiles = <Widget>[
      ValueListenableBuilder<List<Map<String, dynamic>>>(
        valueListenable: savedIdeas.ideas,
        builder: (context, ideas, _) => StatusTile(
          label: s.savedIdeasTitle,
          value: s.digits(ideas.length),
          dotColor: AppColors.copper,
          hint: s.savedIdeasTileHint,
          // The counter used to be dead: tapping it did nothing (user report,
          // Dec 5). It now opens the Saved ideas screen.
          onTap: () => Navigator.of(context)
              .push(MaterialPageRoute<void>(builder: (_) => const SavedIdeasScreen())),
        ),
      ),
    ];
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        PageHeader(eyebrow: s.eyebrow, title: s.dashboard, subtitle: s.headerSub),
        const SizedBox(height: 24),
        SectionHeader(numeral: 'I.', label: s.overview),
        const SizedBox(height: 16),
        for (final tile in tiles) ...[
          tile,
          const SizedBox(height: 12),
        ],
        const _BackendStats(),
        const SizedBox(height: 8),
        GenerateCard(title: s.generateTitle, subtitle: s.generateSub, onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const GenerateScreen()))),
        const SizedBox(height: 24),
        SectionHeader(numeral: 'II.', label: s.latestIdeas),
        const SizedBox(height: 16),
        if (sampleIdeas.isEmpty)
          Text(s.ideasEmpty, style: const TextStyle(color: AppColors.textSecondary, height: 1.5))
        else
          for (final idea in sampleIdeas) ...[
            _IdeaCard(idea: idea, onTap: () => onOpenIdea(idea)),
            const SizedBox(height: 12),
          ],
      ],
    );
  }
}

class _IdeaCard extends StatelessWidget {
  const _IdeaCard({required this.idea, required this.onTap});
  final SampleIdea idea;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    final score = scoring.overallScore(idea.ratings);
    final bandColor = statusColor(switch (scoring.bandFor(score)) {
      'exceptional' || 'strong' => 'ok',
      'good' => 'degraded',
      _ => 'failed',
    });
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(16),
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: AppColors.surface,
            border: Border.all(color: AppColors.border),
            borderRadius: BorderRadius.circular(16),
          ),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(s.isAr ? idea.nameAr : idea.nameEn, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                    const SizedBox(height: 4),
                    Text(
                      s.isAr ? idea.descAr : idea.descEn,
                      style: const TextStyle(fontSize: 13, color: AppColors.textSecondary),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                decoration: BoxDecoration(
                  color: bandColor.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: bandColor.withValues(alpha: 0.45)),
                ),
                child: Text(s.digits(score), style: mono(14, color: bandColor, weight: FontWeight.w700)),
              ),
              const SizedBox(width: 4),
              const Icon(Icons.chevron_right, color: AppColors.textSecondary),
            ],
          ),
        ),
      ),
    );
  }
}

/// Real backend counts (/api/v1/stats). Nothing is drawn until the backend
/// answers; on failure it shows one plain line, never invented numbers.
class _BackendStats extends StatefulWidget {
  const _BackendStats();
  @override
  State<_BackendStats> createState() => _BackendStatsState();
}

class _BackendStatsState extends State<_BackendStats> {
  Map<String, dynamic>? _st;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    BackendBuilds().stats().then((v) {
      if (mounted) setState(() => _st = v);
    }).catchError((Object _) {
      if (mounted) setState(() => _failed = true);
    });
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    final st = _st;
    if (st == null) {
      if (!_failed) return const SizedBox.shrink();
      return Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: Text(
          s.isAr ? 'أرقام الخادم غير متاحة الآن (تعذر الاتصال).' : 'Backend numbers unavailable right now (could not connect).',
          style: const TextStyle(fontSize: 13, color: AppColors.textSecondary),
        ),
      );
    }
    String n(String k) => st[k] is num ? s.digits(st[k] as num) : '-';
    Widget row(Widget a, Widget b) => Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Row(children: [Expanded(child: a), const SizedBox(width: 12), Expanded(child: b)]),
        );
    return Column(children: [
      row(StatusTile(label: s.statTotalIdeas, value: n('total_ideas'), dotColor: AppColors.info),
          StatusTile(label: s.statApproved, value: n('approved'), dotColor: AppColors.ok)),
      row(StatusTile(label: s.statRejected, value: n('rejected'), dotColor: AppColors.failed),
          StatusTile(label: s.statAppsGenerated, value: n('apps_generated'), dotColor: AppColors.violet)),
      row(StatusTile(label: s.statBuildsOk, value: n('builds_ok'), dotColor: AppColors.ok),
          StatusTile(label: s.statBuildsFailed, value: n('builds_failed'), dotColor: AppColors.failed)),
      Text(
        s.isAr ? 'أرقام حقيقية من الخادم. سجل البناء بينمحي مع إعادة نشره.' : 'Real numbers from the backend. Build history resets when it redeploys.',
        style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
      ),
    ]);
  }
}
