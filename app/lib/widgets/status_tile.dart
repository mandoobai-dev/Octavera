import 'package:flutter/material.dart';

import '../theme.dart';

/// Dashboard stat tile: mono label + dot, mono value, optional hint.
class StatusTile extends StatelessWidget {
  const StatusTile({super.key, required this.label, required this.value, required this.dotColor, this.hint});
  final String label;
  final String value;
  final Color dotColor;
  final String? hint;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        border: Border.all(color: AppColors.border),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              Container(width: 8, height: 8, decoration: BoxDecoration(color: dotColor, shape: BoxShape.circle)),
              const SizedBox(width: 8),
              Expanded(child: Text(label, style: mono(11, color: AppColors.labelMuted), overflow: TextOverflow.ellipsis)),
            ],
          ),
          const SizedBox(height: 10),
          Text(value, style: mono(24, weight: FontWeight.w700)),
          if (hint != null) ...[
            const SizedBox(height: 6),
            Text(hint!, style: const TextStyle(fontSize: 13, color: AppColors.textSecondary)),
          ],
        ],
      ),
    );
  }
}
