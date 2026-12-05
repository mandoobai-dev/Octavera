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
import '../widgets/spec_components.dart';

/// Design gallery: every component in one place, in both languages, per the
/// design spec rule that the gallery is reviewed before real screens.
class GalleryScreen extends StatefulWidget {
  const GalleryScreen({super.key});

  @override
  State<GalleryScreen> createState() => _GalleryScreenState();
}

class _GalleryScreenState extends State<GalleryScreen> {
  bool _src1 = true;
  bool _src2 = false;

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.drawerGallery)),
      body: GlowBackground(child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SectionHeader(numeral: 'I.', label: s.galleryTitle),
          const SizedBox(height: 16),
          const SampleBanner(),
          const SizedBox(height: 20),
          IntrinsicHeight(child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(child: StatusTile(label: s.statTotalIdeas, value: s.digits(12), dotColor: AppColors.info, hint: s.liveDataNote)),
              const SizedBox(width: 12),
              Expanded(child: StatusTile(label: s.statBuildsOk, value: s.digits(5), dotColor: AppColors.ok)),
            ],
          )),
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
          SectionHeader(numeral: 'II.', label: s.gHeader),
          const SizedBox(height: 12),
          PageHeader(title: s.dashboard, subtitle: s.headerSub, chip: s.sampleData),
          const SizedBox(height: 24),
          SectionHeader(numeral: 'III.', label: s.gStepper),
          const SizedBox(height: 12),
          BuildStepper(steps: [
            (s.stepPlan, BuildStepState.done, s.statusLabel('ok')),
            (s.stepGenerate, BuildStepState.done, s.statusLabel('ok')),
            (s.stepAnalyze, BuildStepState.active, '...'),
            (s.stepBuild, BuildStepState.pending, s.statusIdle),
            (s.stepPackage, BuildStepState.pending, s.statusIdle),
          ]),
          const SizedBox(height: 12),
          const GradientBar(fraction: 0.55),
          const SizedBox(height: 24),
          SectionHeader(numeral: 'IV.', label: s.gArtifacts),
          const SizedBox(height: 12),
          ArtifactRow(icon: Icons.android, name: s.artApk, meta: '${s.digitsText('46.9')} ${s.kb} · ${s.versionLabel} ${s.digitsText('0.1.1')}', sha: 'SHA-256 3a465777…265531b', signText: s.signDebug),
          const SizedBox(height: 12),
          ArtifactRow(icon: Icons.folder_zip_outlined, name: s.artZip, meta: '${s.digitsText('0.1')} ${s.kb} · ${s.versionLabel} ${s.digitsText('0.1.1')}', sha: 'SHA-256 9eda0de3…3c3508', signText: s.signDebug),
          const SizedBox(height: 24),
          SectionHeader(numeral: 'V.', label: s.gQuota),
          const SizedBox(height: 12),
          QuotaBar(name: 'Gemini', usedText: '${s.digits(120)} / ${s.digits(500)}', fraction: 0.24, statusKey: 'ok', statusText: s.statusOk),
          const SizedBox(height: 12),
          QuotaBar(name: 'OpenRouter', usedText: '${s.digits(44)} / ${s.digits(50)}', fraction: 0.88, statusKey: 'degraded', statusText: s.statusDegraded),
          const SizedBox(height: 24),
          SectionHeader(numeral: 'VI.', label: s.gSources),
          const SizedBox(height: 12),
          SourceRow(name: s.sourceName1, detail: '${s.lastFetch} ${s.digitsText('14:20')}', enabled: _src1, onChanged: (v) => setState(() => _src1 = v)),
          const SizedBox(height: 12),
          SourceRow(name: s.sourceName2, detail: '${s.lastFetch} ${s.digitsText('13:05')}', enabled: _src2, onChanged: (v) => setState(() => _src2 = v), chipText: s.rateLimit),
          const SizedBox(height: 24),
          SectionHeader(numeral: 'VII.', label: s.gProjects),
          const SizedBox(height: 12),
          ProjectCard(name: 'Focus Sprints', category: s.isAr ? 'إنتاجية' : 'Productivity', versionLabel: s.versionLabel, version: s.digitsText('0.1.1'), statusKey: 'ok', statusText: s.projBuilt),
          const SizedBox(height: 12),
          ProjectCard(name: 'Split Quick', category: s.isAr ? 'أدوات' : 'Tools', versionLabel: s.versionLabel, version: s.digitsText('0.1.0'), statusKey: 'degraded', statusText: s.projBuilding),
          const SizedBox(height: 24),
          SectionHeader(numeral: 'VIII.', label: s.gControls),
          const SizedBox(height: 12),
          Wrap(spacing: 8, runSpacing: 8, children: [
            PillChip(label: s.chipAll, selected: true),
            PillChip(label: s.chipApproved, selected: false),
            PillChip(label: s.chipRejected, selected: false),
          ]),
          const SizedBox(height: 12),
          SegmentTabs(labels: [s.tabLog, s.tabHistory], index: 0),
          const SizedBox(height: 24),
        ],
      )),
    );
  }
}
