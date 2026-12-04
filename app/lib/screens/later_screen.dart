import 'package:flutter/material.dart';

import '../l10n.dart';
import '../theme.dart';

/// Honest placeholder for the screens later milestones deliver (plan sec. 16:
/// document unavailable features honestly; no fake functionality).
class LaterScreen extends StatelessWidget {
  const LaterScreen({super.key, required this.title});
  final String title;

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.construction_outlined, size: 44, color: AppColors.copper),
            const SizedBox(height: 16),
            Text(s.laterTitle, style: mono(12, color: AppColors.labelMuted)),
            const SizedBox(height: 8),
            Text(title, style: Theme.of(context).textTheme.titleLarge, textAlign: TextAlign.center),
            const SizedBox(height: 10),
            Text(s.laterBody, style: const TextStyle(fontSize: 15, color: AppColors.textSecondary), textAlign: TextAlign.center),
          ],
        ),
      ),
    );
  }
}
