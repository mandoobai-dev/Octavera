import 'package:flutter/material.dart';

import '../l10n.dart';
import '../theme.dart';

/// Every screen that shows sample data carries this banner (plan sec. 16:
/// never show fake results as real).
class SampleBanner extends StatelessWidget {
  const SampleBanner({super.key});

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: AppColors.degraded.withValues(alpha: 0.10),
        border: Border.all(color: AppColors.degraded.withValues(alpha: 0.45)),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(width: 8, height: 8, decoration: const BoxDecoration(color: AppColors.degraded, shape: BoxShape.circle)),
          const SizedBox(width: 8),
          Text(s.sampleData, style: mono(12, color: AppColors.degraded).copyWith(letterSpacing: s.isAr ? 0 : 1.2)),
        ],
      ),
    );
  }
}
