import 'package:flutter/material.dart';

import '../data/sample_data.dart';
import '../data/scoring.dart' as scoring;
import '../l10n.dart';
import '../theme.dart';
import '../widgets/criterion_row.dart';
import '../widgets/sample_banner.dart';
import '../widgets/score_ring.dart';
import '../widgets/section_header.dart';
import '../widgets/status_chip.dart';

/// Screens 3+4 of 15: idea details with the scoring and manager report.
/// The score is computed here from sample ratings by data/scoring.dart,
/// the same deterministic formula the backend uses.
class ScoreDetailScreen extends StatelessWidget {
  const ScoreDetailScreen({super.key, required this.idea});
  final SampleIdea idea;

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    final score = scoring.overallScore(idea.ratings);
    final confidence = scoring.evidenceConfidence(idea.evidenceStrength);
    final band = scoring.bandFor(score);
    final bandKey = switch (band) { 'exceptional' || 'strong' => 'ok', 'good' => 'degraded', _ => 'failed' };
    return Scaffold(
      appBar: AppBar(title: Text(s.isAr ? idea.nameAr : idea.nameEn)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const SampleBanner(),
          const SizedBox(height: 16),
          Text(s.isAr ? idea.descAr : idea.descEn, style: const TextStyle(fontSize: 15, color: AppColors.textSecondary)),
          const SizedBox(height: 20),
          Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              ScoreRing(score: score),
              const SizedBox(width: 20),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(s.evidenceConfidence, style: mono(11, color: AppColors.labelMuted).copyWith(letterSpacing: s.isAr ? 0 : 1.2)),
                    const SizedBox(height: 8),
                    Text('${s.digits(confidence.round())}%', style: mono(20, weight: FontWeight.w700)),
                    const SizedBox(height: 8),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(5),
                      child: SizedBox(
                        height: 10,
                        child: Stack(
                          fit: StackFit.expand,
                          children: [
                            const ColoredBox(color: Color(0x0FFFFFFF)),
                            FractionallySizedBox(
                              widthFactor: confidence / 100,
                              alignment: AlignmentDirectional.centerStart,
                              child: const ColoredBox(color: AppColors.info),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 20),
          StatusChip(statusKey: bandKey, label: s.bandLabel(band)),
          const SizedBox(height: 28),
          SectionHeader(numeral: 'I.', label: s.criteriaTitle),
          const SizedBox(height: 16),
          for (final entry in scoring.criteria.entries) ...[
            CriterionRow(
              name: s.criterionName(entry.key),
              pointsText: s.digitsText(scoring.formatPoints(scoring.criterionPoints(entry.key, idea.ratings[entry.key]!))),
              weightText: s.digits(entry.value),
              fraction: scoring.median(idea.ratings[entry.key]!) / 10,
            ),
            const SizedBox(height: 16),
          ],
          const SizedBox(height: 12),
          SectionHeader(numeral: 'II.', label: s.votesTitle),
          const SizedBox(height: 16),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final v in idea.votes.entries)
                StatusChip(statusKey: v.value ? 'ok' : 'failed', label: '${s.managerName(v.key)}: ${v.value ? s.voteApprove : s.voteReject}'),
            ],
          ),
          const SizedBox(height: 28),
          SectionHeader(numeral: 'III.', label: s.strengthsTitle),
          const SizedBox(height: 12),
          _BulletList(items: s.isAr ? idea.strengthsAr : idea.strengthsEn, color: AppColors.ok),
          const SizedBox(height: 20),
          SectionHeader(numeral: 'IV.', label: s.weaknessesTitle),
          const SizedBox(height: 12),
          _BulletList(items: s.isAr ? idea.weaknessesAr : idea.weaknessesEn, color: AppColors.degraded),
          const SizedBox(height: 20),
          SectionHeader(numeral: 'V.', label: s.risksTitle),
          const SizedBox(height: 12),
          _BulletList(items: s.isAr ? idea.risksAr : idea.risksEn, color: AppColors.failed),
          const SizedBox(height: 20),
          SectionHeader(numeral: 'VI.', label: s.recommendationTitle),
          const SizedBox(height: 12),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppColors.surface,
              border: Border.all(color: statusColor(bandKey).withValues(alpha: 0.45)),
              borderRadius: BorderRadius.circular(16),
            ),
            child: Text(s.bandLabel(band), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}

class _BulletList extends StatelessWidget {
  const _BulletList({required this.items, required this.color});
  final List<String> items;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        for (final item in items)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Padding(
                  padding: const EdgeInsets.only(top: 7),
                  child: Container(width: 7, height: 7, decoration: BoxDecoration(color: color, shape: BoxShape.circle)),
                ),
                const SizedBox(width: 10),
                Expanded(child: Text(item, style: const TextStyle(fontSize: 15))),
              ],
            ),
          ),
      ],
    );
  }
}
