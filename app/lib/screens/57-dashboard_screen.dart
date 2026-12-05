import 'package:flutter/material.dart';

import '../data/sample_data.dart';
import '../data/scoring.dart' as scoring;
import '../l10n.dart';
import '../theme.dart';
import '../widgets/spec_components.dart';
import 'generate_screen.dart';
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
    final tiles = <Widget>[
      StatusTile(label: s.statTotalIdeas, value: s.digits(12), dotColor: AppColors.info, hint: s.hintTotal),
      StatusTile(label: s.statApproved, value: s.digits(3), dotColor: AppColors.ok, hint: s.hintApproved),
      StatusTile(label: s.statRejected, value: s.digits(4), dotColor: AppColors.failed, hint: s.hintRejected),
      StatusTile(label: s.statAppsGenerated, value: s.digits(2), dotColor: AppColors.violet, hint: s.hintApps),
      StatusTile(label: s.statBuildsOk, value: s.digits(5), dotColor: AppColors.ok, hint: s.hintOk),
      StatusTile(label: s.statBuildsFailed, value: s.digits(1), dotColor: AppColors.failed, hint: s.hintFailed),
      StatusTile(label: s.statActiveTasks, value: s.digits(3), dotColor: AppColors.degraded, hint: s.hintTasks),
    ];
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        PageHeader(eyebrow: s.eyebrow, title: s.dashboard, subtitle: s.headerSub, chip: s.sampleData),
        const SizedBox(height: 24),
        SectionHeader(numeral: 'I.', label: s.overview),
        const SizedBox(height: 16),
        for (var i = 0; i < tiles.length; i += 2) ...[
          if (i + 1 < tiles.length)
            Row(children: [Expanded(child: tiles[i]), const SizedBox(width: 12), Expanded(child: tiles[i + 1])])
          else
            tiles[i], // 7th tile full width (design spec)
          const SizedBox(height: 12),
        ],
        const SizedBox(height: 8),
        GenerateCard(title: s.generateTitle, subtitle: s.generateSub, onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const GenerateScreen()))),
        const SizedBox(height: 24),
        SectionHeader(numeral: 'II.', label: s.latestIdeas),
        const SizedBox(height: 16),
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
