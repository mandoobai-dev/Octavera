import 'package:flutter/material.dart';

import '../theme.dart';

/// Status colour always comes with a text label (design spec rule).
class StatusChip extends StatelessWidget {
  const StatusChip({super.key, required this.statusKey, required this.label});
  final String statusKey;
  final String label;

  @override
  Widget build(BuildContext context) {
    final color = statusColor(statusKey);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withValues(alpha: 0.40)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(width: 7, height: 7, decoration: BoxDecoration(color: color, shape: BoxShape.circle)),
          const SizedBox(width: 6),
          Flexible(
            child: Text(label, style: TextStyle(fontSize: 12, color: color, fontWeight: FontWeight.w600), overflow: TextOverflow.ellipsis, maxLines: 1),
          ),
        ],
      ),
    );
  }
}
