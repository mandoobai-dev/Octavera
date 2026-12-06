import 'package:flutter/material.dart';

import '../l10n.dart';
import '../theme.dart';

/// Dashboard stat tile: mono label + dot, mono value, optional hint.
class StatusTile extends StatelessWidget {
  const StatusTile({super.key, required this.label, required this.value, required this.dotColor, this.hint, this.onTap});
  final String label;
  final String value;
  final Color dotColor;
  final String? hint;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final isAr = S.of(context).isAr;
    final tile = Container(
      constraints: const BoxConstraints(minHeight: 112),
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
              Expanded(child: Text(isAr ? label : label.toUpperCase(), style: mono(11, color: AppColors.labelMuted).copyWith(letterSpacing: isAr ? 0 : 0.8), maxLines: 2, overflow: TextOverflow.ellipsis)),
              if (onTap != null)
                Icon(Directionality.of(context) == TextDirection.rtl ? Icons.chevron_left : Icons.chevron_right,
                    size: 16, color: AppColors.labelMuted),
            ],
          ),
          const SizedBox(height: 10),
          Text(value, style: TextStyle(fontSize: 36, fontWeight: FontWeight.w300, height: 1.1, color: AppColors.text, fontFamily: isAr ? 'IBMPlexSansArabic' : 'Inter')),
          if (hint != null) ...[
            const SizedBox(height: 6),
            Text(hint!, style: const TextStyle(fontSize: 13, color: AppColors.textSecondary)),
          ],
        ],
      ),
    );
    if (onTap == null) return tile;
    return Material(
      color: Colors.transparent,
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: tile,
      ),
    );
  }
}
