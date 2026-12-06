import 'package:flutter/material.dart';

import '../l10n.dart';
import '../theme.dart';

/// Serif italic roman numeral in copper + hairline + small mono label
/// (design spec: "Section header"). The mono label is uppercase in English
/// only; Arabic labels use normal case in IBM Plex Sans Arabic.
int _roman(String r) {
  const v = {'I': 1, 'V': 5, 'X': 10};
  var t = 0;
  final x = r.replaceAll('.', '');
  for (var i = 0; i < x.length; i++) {
    final c = v[x[i]]!;
    final n = i + 1 < x.length ? v[x[i + 1]]! : 0;
    t += c < n ? -c : c;
  }
  return t;
}

class SectionHeader extends StatelessWidget {
  const SectionHeader({super.key, required this.numeral, required this.label});
  final String numeral;
  final String label;

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Text(
          s.isAr ? '${s.digits(_roman(numeral))}.' : numeral,
          style: s.isAr
              // No Naskh font bundled; Arabic numeral uses Plex bold (deviation
              // logged with the owner).
              ? const TextStyle(fontFamily: 'IBMPlexSansArabic', fontSize: 20, fontWeight: FontWeight.w700, color: AppColors.copper)
              : const TextStyle(fontFamily: 'InstrumentSerif', fontStyle: FontStyle.italic, fontSize: 22, color: AppColors.copper),
        ),
        const SizedBox(width: 10),
        Container(width: 28, height: 1, color: AppColors.border),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            s.isAr ? label : label.toUpperCase(),
            style: mono(12, color: AppColors.labelMuted).copyWith(letterSpacing: s.isAr ? 0 : 1.5),
            overflow: TextOverflow.ellipsis,
          ),
        ),
      ],
    );
  }
}
