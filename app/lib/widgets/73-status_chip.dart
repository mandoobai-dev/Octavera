import 'package:flutter/material.dart';

import '../l10n.dart';
import '../theme.dart';

/// Status colour always comes with a text label (design spec rule).
class StatusChip extends StatelessWidget {
  const StatusChip({super.key, required this.statusKey, required this.label});
  final String statusKey;
  final String label;

  @override
  Widget build(BuildContext context) {
    final color = statusColor(statusKey);
    final isAr = S.of(context).isAr;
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
            child: Text(isAr ? label : label.toUpperCase(), style: (isAr ? const TextStyle(fontFamily: 'IBMPlexSansArabic') : mono(11)).copyWith(fontSize: isAr ? 12 : 11, color: color, fontWeight: FontWeight.w600, letterSpacing: isAr ? 0 : 1.0), overflow: TextOverflow.ellipsis, maxLines: 1),
          ),
        ],
      ),
    );
  }
}
