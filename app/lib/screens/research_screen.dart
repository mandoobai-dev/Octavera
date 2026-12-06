import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../l10n.dart';
import '../services/backend_builds.dart';
import '../theme.dart';
import '../widgets/section_header.dart';

const researchAsset = 'assets/data/research_result.json';

/// Screen 6 of 15: research sources (plan sec. 6). Shows REAL findings fetched
/// from public APIs (URL and retrieval time per fact) and the sources that are
/// unavailable, with the reason. Findings are saved output of the backend's
/// research connectors, not sample text.
class ResearchScreen extends StatefulWidget {
  const ResearchScreen({super.key, this.json});
  final String? json;

  @override
  State<ResearchScreen> createState() => _ResearchScreenState();
}

class _ResearchScreenState extends State<ResearchScreen> {
  String? get json => widget.json;
  final _q = TextEditingController();
  bool _busy = false;
  String? _liveQuery;
  List<Map<String, dynamic>> _findings = const [];
  Map<String, dynamic> _errors = const {};
  String? _failure;

  @override
  void dispose() {
    _q.dispose();
    super.dispose();
  }

  Future<void> _search() async {
    final q = _q.text.trim();
    if (q.isEmpty || _busy) return;
    setState(() {
      _busy = true;
      _failure = null;
    });
    try {
      final r = await BackendBuilds().research(q);
      if (!mounted) return;
      setState(() {
        _liveQuery = q;
        _findings = [for (final f in (r['findings'] as List? ?? const [])) if (f is Map) f.cast<String, dynamic>()];
        _errors = (r['errors'] as Map?)?.cast<String, dynamic>() ?? const {};
        _busy = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _failure = e is BuildException ? e.detail : '$e';
        _busy = false;
      });
    }
  }

  /// Live mode: type a keyword, get only the sources that found something,
  /// and one short line for those that did not.
  Widget _live(S s) {
    final ar = s.isAr;
    final names = {for (final f in _findings) f['connector'] as String};
    return ListView(padding: const EdgeInsets.all(16), children: [
      _banner(s),
      const SizedBox(height: 16),
      Row(children: [
        Expanded(
          child: TextField(
            key: const Key('research-query'),
            controller: _q,
            textInputAction: TextInputAction.search,
            onSubmitted: (_) => _search(),
            decoration: InputDecoration(hintText: ar ? 'اكتب كلمة عامة، مثل: habit tracker' : 'Type a generic keyword, e.g. habit tracker'),
          ),
        ),
        const SizedBox(width: 8),
        FilledButton(
          key: const Key('research-go'),
          onPressed: _busy ? null : _search,
          child: Text(_busy ? (ar ? 'جاري البحث...' : 'Searching...') : (ar ? 'ابحث' : 'Search')),
        ),
      ]),
      const SizedBox(height: 8),
      Text(
        ar ? 'بنعرض بس المصادر اللي لقت نتيجة. لا تكتب بيانات شخصية.' : 'Only sources that found something are shown. No personal data.',
        style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
      ),
      const SizedBox(height: 16),
      if (_failure != null) Text(ar ? 'تعذر الوصول للخادم: $_failure' : 'Could not reach the backend: $_failure', style: const TextStyle(color: AppColors.failed)),
      if (_liveQuery != null) ...[
        SectionHeader(numeral: 'I.', label: "${ar ? 'استعلام' : 'QUERY'}: $_liveQuery"),
        const SizedBox(height: 12),
        if (_findings.isEmpty) Text(ar ? 'ما لقى أي مصدر نتيجة.' : 'No source found a result.', style: const TextStyle(color: AppColors.textSecondary)),
        for (final f in _findings) ...[
          _finding(s, f),
          const SizedBox(height: 10),
        ],
        if (_errors.isNotEmpty)
          Text(
            (ar ? 'ما رجّعت نتيجة: ' : 'No result from: ') + [for (final e in _errors.entries) '${e.key} (${e.value})'].join(', '),
            style: const TextStyle(fontSize: 12, color: AppColors.textSecondary, height: 1.4),
          ),
        if (names.isNotEmpty) const SizedBox(height: 4),
      ],
      const SizedBox(height: 16),
      Theme(
        data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
        child: ExpansionTile(
          tilePadding: EdgeInsets.zero,
          title: Text(ar ? 'مصادر غير متاحة (أربعة)' : 'Sources not available (4)', style: const TextStyle(fontSize: 14)),
          children: [
            for (final k in _unavail.keys)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Align(
                  alignment: AlignmentDirectional.centerStart,
                  child: Text('${_unavail[k]![0]}: ${_unavail[k]![1]}', style: const TextStyle(color: AppColors.textSecondary, height: 1.4)),
                ),
              ),
          ],
        ),
      ),
    ]);
  }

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
      body: widget.json == null ? _live(s) : FutureBuilder<Map<String, dynamic>>(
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
