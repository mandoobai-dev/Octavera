import 'package:flutter/material.dart';

import '../data/sample_data.dart';
import '../l10n.dart';
import '../theme.dart';
import '../widgets/manager_card.dart';
import 'collaboration_screen.dart';
import '../widgets/spec_components.dart';
import '../widgets/section_header.dart';

/// Screen 5 of 15: the eight AI managers (plan sec. 3).
class ManagersScreen extends StatelessWidget {
  const ManagersScreen({super.key});

  static const _tints = [
    AppColors.copper,
    Color(0xFFD05AA6),
    AppColors.blue,
    AppColors.violet,
    AppColors.degraded,
    AppColors.info,
    AppColors.ok,
    AppColors.copperMid,
  ];

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        PageHeader(title: s.managersHead, subtitle: s.managersSub, chip: s.sampleData),
        const SizedBox(height: 16),
        OutlinedButton.icon(
          onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CollaborationScreen())),
          icon: const Icon(Icons.forum_outlined),
          label: Text(s.isAr ? 'عرض تشغيل حقيقي (سجل التعاون)' : 'View live run (collaboration log)'),
        ),
        const SizedBox(height: 20),
        SectionHeader(numeral: 'I.', label: s.managersTitle),
        const SizedBox(height: 16),
        for (var i = 0; i < sampleManagers.length; i++) ...[
          ManagerCard(
            number: i + 1,
            tint: _tints[i],
            name: s.managerName(sampleManagers[i].key),
            role: s.managerRole(sampleManagers[i].key),
            statusKey: sampleManagers[i].status,
            statusText: s.statusLabel(sampleManagers[i].status),
            providerLabel: s.providerLabel,
            provider: sampleManagers[i].provider,
            lastRunLabel: s.lastRunLabel,
            lastRun: s.isAr ? sampleManagers[i].lastRunAr : sampleManagers[i].lastRunEn,
          ),
          const SizedBox(height: 12),
        ],
      ],
    );
  }
}
