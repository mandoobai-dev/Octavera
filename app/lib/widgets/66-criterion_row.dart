import 'package:flutter/material.dart';

import '../theme.dart';

/// One criterion: name, points out of weight, violet-to-copper gradient bar.
class CriterionRow extends StatelessWidget {
  const CriterionRow({super.key, required this.name, required this.pointsText, required this.weightText, required this.fraction});
  final String name;
  final String pointsText;
  final String weightText;
  final double fraction;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(
          children: [
            Expanded(child: Text(name, style: const TextStyle(fontSize: 15))),
            // Separate widgets in an LTR row: this engine renders Arabic-Indic
            // digit runs as RTL text, so a single string would flip to
            // "max / value". Composing it keeps value / max in every locale.
            Directionality(
              textDirection: TextDirection.ltr,
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(pointsText, style: mono(13, color: AppColors.textSecondary)),
                  Text(' / ', style: mono(13, color: AppColors.textSecondary)),
                  Text(weightText, style: mono(13, color: AppColors.textSecondary)),
                ],
              ),
            ),
          ],
        ),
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
                  widthFactor: fraction.clamp(0.0, 1.0),
                  alignment: AlignmentDirectional.centerStart,
                  child: const DecoratedBox(decoration: BoxDecoration(gradient: AppColors.criterionGradient)),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
