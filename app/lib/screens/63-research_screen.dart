import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../l10n.dart';
import '../theme.dart';
import '../widgets/section_header.dart';

const researchAsset = 'assets/data/research_result.json';

/// Screen 6 of 15: research sources (plan sec. 6). Shows REAL findings fetched
/// from public APIs (URL and retrieval time per fact) and the sources that are
/// unavailable, with the reason. Findings are saved output of the backend's
/// research connectors, not sample text.
class ResearchScreen extends StatelessWidget {
  const ResearchScreen({super.key, this.json});
  final String? json;

  Future<Map<String, dynamic>> _load() async =>
      jsonDecode(json ?? await rootBundle.loadString(researchAsset)) as Map<String, dynamic>;

  static const _crit = {
    'differentiation': ['Competition', 'المنافسة'],
    'development_simplicity': ['Reusable code', 'كود قابل لإعادة الاستخدام'],
    'problem_importance': ['Developer interest', 'اهتمام المطورين'],
    'free_feasibility': ['Free feasibility', 'إمكانية التنفيذ مجاناً'],
  };
  static const _unavail = {
    'google_trends': ['Google Trends', 'لا توجد واجهة رسمية عامة؛ الاستخراج غير مسموح بشروطها'],
    'reddit': ['Reddit', 'تحتاج واجهتها تطبيقاً معتمداً وبيانات OAuth؛ غير مفعّلة بعد'],
    'product_hunt': ['Product Hunt', 'تحتاج رمز مطور ولها حدود للاستخدام التجاري؛ غير مفعّلة بعد'],
    'app_stores': ['App stores', 'لا توجد واجهة بحث مجانية عامة؛ استخراج الصفحات غير مسموح'],
  };

  String _date(String iso) => iso.replaceFirst('T', ' ').substring(0, 16);

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.isAr ? 'مصادر البحث' : 'Research sources')),
      body: FutureBuilder<Map<String, dynamic>>(
        future: _load(),
        builder: (context, snap) {
          if (snap.hasError) return Center(child: Text(s.isAr ? 'تعذر تحميل البيانات' : 'Could not load data'));
          if (!snap.hasData) return const Center(child: CircularProgressIndicator());
          final d = snap.data!;
          final qs = (d['queries'] as List).cast<Map<String, dynamic>>();
          final un = (d['unavailable'] as Map<String, dynamic>);
          return ListView(padding: const EdgeInsets.all(16), children: [
            _banner(s),
            const SizedBox(height: 20),
            for (var i = 0; i < qs.length; i++) ...[
              SectionHeader(numeral: ['I.', 'II.', 'III.'][i], label: "${s.isAr ? 'استعلام' : 'QUERY'}: ${qs[i]['query']}"),
              const SizedBox(height: 12),
              for (final f in (qs[i]['findings'] as List).cast<Map<String, dynamic>>()) ...[
                _finding(s, f),
                const SizedBox(height: 10),
              ],
              for (final e in (qs[i]['errors'] as Map<String, dynamic>).entries)
                Text('${e.key}: ${e.value}', style: const TextStyle(color: AppColors.failed)),
              const SizedBox(height: 14),
            ],
            SectionHeader(numeral: 'IV.', label: s.isAr ? 'مصادر غير متاحة' : 'UNAVAILABLE SOURCES'),
            const SizedBox(height: 12),
            for (final k in un.keys)
              Container(
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: AppColors.degraded.withValues(alpha: 0.4)),
                ),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(_unavail[k]![0], style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(s.isAr ? _unavail[k]![1] : un[k] as String, style: const TextStyle(color: AppColors.textSecondary, height: 1.4)),
                ]),
              ),
          ]);
        },
      ),
    );
  }

  Widget _banner(S s) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: AppColors.ok.withValues(alpha: 0.10),
          border: Border.all(color: AppColors.ok.withValues(alpha: 0.45)),
          borderRadius: BorderRadius.circular(10),
        ),
        child: Text(
          s.isAr ? 'نتائج حقيقية من واجهات عامة، لكل حقيقة رابط ووقت جلب' : 'REAL results from public APIs; every fact has its URL and fetch time',
          style: mono(12, color: AppColors.ok).copyWith(letterSpacing: s.isAr ? 0 : 0.4),
        ),
      );

  Widget _finding(S s, Map<String, dynamic> f) {
    final c = _crit[f['criterion']] ?? [f['criterion'] as String, f['criterion'] as String];
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text((f['connector'] as String).toUpperCase(), style: mono(12, color: AppColors.info))),
          Text(c[s.isAr ? 1 : 0], style: mono(11, color: AppColors.copper)),
        ]),
        const SizedBox(height: 6),
        Text(f['excerpt'] as String, style: const TextStyle(color: AppColors.textSecondary, height: 1.4)),
        const SizedBox(height: 8),
        Text('${f['source_domain']} · ${s.digitsText(_date(f['retrieved_at'] as String))} UTC',
            style: mono(11, color: AppColors.decorativeMuted)),
      ]),
    );
  }
}
