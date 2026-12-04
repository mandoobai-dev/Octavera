import 'package:flutter/material.dart';

import '../data/sample_data.dart';
import '../data/scoring.dart' as scoring;
import '../l10n.dart';
import '../theme.dart';
import '../widgets/criterion_row.dart';
import '../widgets/gradient_button.dart';
import '../widgets/manager_card.dart';
import '../widgets/sample_banner.dart';
import '../widgets/score_ring.dart';
import '../widgets/section_header.dart';
import '../widgets/status_chip.dart';
import '../widgets/status_tile.dart';

/// Design gallery: every component in one place, in both languages, per the
/// design spec rule that the gallery is reviewed before real screens.
class GalleryScreen extends StatelessWidget {
  const GalleryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.drawerGallery)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SectionHeader(numeral: 'I.', label: s.galleryTitle),
          const SizedBox(height: 16),
          const SampleBanner(),
          const SizedBox(height: 20),
          Row(
            children: [
              Expanded(child: StatusTile(label: s.statTotalIdeas, value: s.digits(12), dotColor: AppColors.info, hint: s.liveDataNote)),
              const SizedBox(width: 12),
              Expanded(child: StatusTile(label: s.statBuildsOk, value: s.digits(5), dotColor: AppColors.ok)),
            ],
          ),
          const SizedBox(height: 20),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              StatusChip(statusKey: 'ok', label: s.statusOk),
              StatusChip(statusKey: 'degraded', label: s.statusDegraded),
              StatusChip(statusKey: 'failed', label: s.statusLabel('failed')),
              StatusChip(statusKey: 'idle', label: s.statusIdle),
            ],
          ),
          const SizedBox(height: 20),
          ManagerCard(
            number: 1,
            tint: AppColors.copper,
            name: s.managerName('innovation'),
            role: s.managerRole('innovation'),
            statusKey: 'ok',
            statusText: s.statusOk,
            providerLabel: s.providerLabel,
            provider: 'gemini-2.0-flash',
            lastRunLabel: s.lastRunLabel,
            lastRun: s.isAr ? 'قبل ساعتين' : '2 h ago',
          ),
          const SizedBox(height: 20),
          Center(child: ScoreRing(score: scoring.overallScore(sampleIdeas.first.ratings))),
          const SizedBox(height: 20),
          CriterionRow(name: s.criterionName('problem_importance'), pointsText: s.digits(12), weightText: s.digits(15), fraction: 0.8),
          const SizedBox(height: 20),
          GradientButton(label: s.actionSampleReport, icon: Icons.auto_awesome, onPressed: () {}),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}
