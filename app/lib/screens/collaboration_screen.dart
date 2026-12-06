import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../data/scoring.dart' show criteria;
import '../l10n.dart';
import '../theme.dart';
import '../widgets/section_header.dart';
import '../widgets/status_chip.dart';

const liveResultAsset = 'assets/data/live_result.json';

/// Milestone 2 view: collaboration log and CEO decision of a REAL run.
/// The JSON is the output of POST /api/v1/evaluate (7 managers + CEO through
/// the live provider chain), saved from the GitHub Actions run. It is not
/// sample data and nothing here is scripted. AI text stays in English.
class CollaborationScreen extends StatelessWidget {
  const CollaborationScreen({super.key, this.json});

  /// Injected for tests; the app loads the bundled real run.
  final String? json;

  Future<Map<String, dynamic>> _load() async {
    final raw = json ?? await rootBundle.loadString(liveResultAsset);
    return jsonDecode(raw) as Map<String, dynamic>;
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.isAr ? 'سجل التعاون' : 'Collaboration log')),
      body: FutureBuilder<Map<String, dynamic>>(
        future: _load(),
        builder: (context, snap) {
          if (snap.hasError) {
            return Center(child: Text(s.isAr ? 'تعذر تحميل نتيجة التشغيل' : 'Could not load the run result'));
          }
          if (!snap.hasData) return const Center(child: CircularProgressIndicator());
          return _body(context, s, snap.data!);
        },
      ),
    );
  }

  String _critLabel(S s, String k) => const {
        'problem_importance': ['Problem importance', 'أهمية المشكلة'],
        'audience_potential': ['Audience potential', 'حجم الجمهور'],
        'differentiation': ['Differentiation', 'التميز'],
        'monetization': ['Monetization', 'الربحية'],
        'development_simplicity': ['Development simplicity', 'سهولة التطوير'],
        'free_feasibility': ['Free feasibility', 'إمكانية التنفيذ مجاناً'],
        'viral_potential': ['Viral potential', 'الانتشار'],
        'scalability': ['Scalability', 'قابلية التوسع'],
      }[k]![s.isAr ? 1 : 0];

  String _n(S s, dynamic v) {
    final x = v as num;
    return s.digitsText(x == x.roundToDouble() ? x.toInt().toString() : x.toStringAsFixed(1));
  }

  String _provider(S s, String p) => switch (p) {
        'gemini' => 'Gemini',
        'cloudflare' => 'Cloudflare',
        'groq' => 'Groq',
        'openrouter' => 'OpenRouter',
        _ => p,
      };

  Widget _body(BuildContext context, S s, Map<String, dynamic> d) {
    final status = d['status'] as String;
    final score = d['score'] as Map<String, dynamic>?;
    final msgs = (d['messages'] as List).cast<Map<String, dynamic>>();
    final usage = (d['usage'] as List? ?? []).cast<Map<String, dynamic>>();
    final providerByManager = {for (final u in usage) u['manager'] as String: u['provider'] as String};
    final ok = status == 'approved';
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _liveBanner(s, d['idea_text'] as String),
        const SizedBox(height: 20),
        SectionHeader(numeral: 'I.', label: s.isAr ? 'الفكرة والقرار' : 'IDEA AND DECISION'),
        const SizedBox(height: 12),
        Text(d['idea_text'] as String, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
        const SizedBox(height: 12),
        Row(children: [
          StatusChip(
            statusKey: ok ? 'ok' : (status == 'rejected' ? 'failed' : 'degraded'),
            label: switch (status) {
              'approved' => s.isAr ? 'اعتمدها المدير التنفيذي' : 'Approved by CEO',
              'rejected' => s.isAr ? 'رفضها المدير التنفيذي' : 'Rejected by CEO',
              _ => s.isAr ? 'متوقفة' : 'Blocked',
            },
          ),
          const SizedBox(width: 10),
          if (score != null)
            Text('${_n(s, score['overall'])} / ${s.digits(100)}', style: mono(14, color: AppColors.copper, weight: FontWeight.w700)),
        ]),
        if (score != null) ...[
          const SizedBox(height: 6),
          Text((score['band_label'] as Map)[s.isAr ? 'ar' : 'en'] as String, style: const TextStyle(color: AppColors.textSecondary)),
          const SizedBox(height: 4),
          Text(
            '${s.isAr ? 'ثقة الأدلة' : 'Evidence confidence'}: ${_n(s, score['evidence_confidence'])} / ${s.digits(100)}'
            '${(score['evidence_confidence'] as num) == 0 ? ' (${s.noVerifiedEvidence})' : ''}',
            style: mono(12, color: AppColors.textSecondary),
          ),
          const SizedBox(height: 20),
          SectionHeader(numeral: 'II.', label: s.isAr ? 'نقاط المعايير' : 'CRITERIA POINTS'),
          const SizedBox(height: 12),
          for (final e in (score['points'] as Map<String, dynamic>).entries)
            Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Row(children: [
                Expanded(child: Text(_critLabel(s, e.key))),
                Directionality(
                  textDirection: TextDirection.ltr,
                  child: Row(mainAxisSize: MainAxisSize.min, children: [
                    Text(s.digitsText((e.value as num).toStringAsFixed(1)), style: mono(13, color: AppColors.text)),
                    Text(' / ', style: mono(13, color: AppColors.textSecondary)),
                    Text(s.digits(criteria[e.key] ?? 0), style: mono(13, color: AppColors.textSecondary)),
                  ]),
                ),
              ]),
            ),
        ],
        const SizedBox(height: 20),
        SectionHeader(numeral: score != null ? 'III.' : 'II.', label: s.isAr ? 'الرسائل المنظمة' : 'STRUCTURED MESSAGES'),
        const SizedBox(height: 12),
        for (final m in msgs) ...[
          _tile(s, m, providerByManager),
          const SizedBox(height: 10),
        ],
      ],
    );
  }

  Widget _liveBanner(S s, String idea) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: AppColors.ok.withValues(alpha: 0.10),
          border: Border.all(color: AppColors.ok.withValues(alpha: 0.45)),
          borderRadius: BorderRadius.circular(10),
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Container(width: 8, height: 8, decoration: const BoxDecoration(color: AppColors.ok, shape: BoxShape.circle)),
          const SizedBox(width: 8),
          Flexible(
            child: Text(
              s.isAr
                  ? 'سجل محفوظ من تقييم حقيقي سابق لهالفكرة فقط: «$idea». الخادم لسا ما بيحفظ سجل كل تشغيل.'
                  : 'SAVED LOG of one earlier real evaluation, for this idea only: "$idea". The backend does not keep a log for every run yet.',
              style: mono(12, color: AppColors.ok).copyWith(letterSpacing: s.isAr ? 0 : 0.6),
            ),
          ),
        ]),
      );

  Widget _tile(S s, Map<String, dynamic> m, Map<String, String> prov) {
    final kind = m['kind'] as String;
    final sender = m['sender'] as String;
    final body = m['body'] as Map<String, dynamic>;
    final c = switch (kind) {
      'decision' => AppColors.ok,
      'disagreement' => AppColors.degraded,
      'error' => AppColors.failed,
      _ => AppColors.info,
    };
    final label = switch (kind) {
      'decision' => s.isAr ? 'قرار' : 'DECISION',
      'disagreement' => s.isAr ? 'خلاف' : 'DISAGREEMENT',
      'error' => s.isAr ? 'خطأ' : 'ERROR',
      _ => s.isAr ? 'تقرير' : 'REPORT',
    };
    String text;
    if (kind == 'report') {
      final r = (body['ratings'] as Map<String, dynamic>).entries.toList()
        ..sort((a, b) => (a.value as num).compareTo(b.value as num));
      final lo = r.first, hi = r.last;
      final vetoes = (body['veto_reasons'] as List);
      text = '${s.isAr ? 'الأدنى' : 'Lowest'}: ${_critLabel(s, lo.key)} ${_n(s, lo.value)}/10\n'
          '${s.isAr ? 'الأعلى' : 'Highest'}: ${_critLabel(s, hi.key)} ${_n(s, hi.value)}/10\n'
          '${vetoes.isEmpty ? (s.isAr ? 'بلا رفض' : 'No veto') : vetoes.join(', ')}';
    } else if (kind == 'disagreement') {
      text = (body['items'] as List).map((i) {
        final it = i as Map<String, dynamic>;
        final lo = it['low'] as Map, hi = it['high'] as Map;
        return '${_critLabel(s, it['criterion'] as String)}: ${s.managerName(lo['manager'] as String)} ${_n(s, lo['rating'])} '
            '${s.isAr ? 'مقابل' : 'vs'} ${s.managerName(hi['manager'] as String)} ${_n(s, hi['rating'])}';
      }).join('\n');
    } else if (kind == 'decision') {
      final reasons = (body['reasons'] as List).join('\n');
      final risks = (body['risks'] as List);
      text = reasons + (risks.isEmpty ? '' : '\n${s.isAr ? 'المخاطر' : 'Risks'}: ${risks.join('; ')}');
    } else {
      text = body['error']?.toString() ?? '';
    }
    final p = kind == 'disagreement' ? null : prov[sender];
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: kind == 'report' ? AppColors.border : c.withValues(alpha: 0.5)),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Text(_n(s, m['seq']), style: mono(12, color: AppColors.textSecondary)),
          const SizedBox(width: 10),
          Expanded(child: Text(s.managerName(sender), style: const TextStyle(fontWeight: FontWeight.w600), overflow: TextOverflow.ellipsis)),
          const SizedBox(width: 8),
          Text(label, style: mono(11, color: c).copyWith(letterSpacing: s.isAr ? 0 : 1)),
        ]),
        const SizedBox(height: 6),
        Text(text, style: const TextStyle(color: AppColors.textSecondary, height: 1.4)),
        if (p != null) ...[
          const SizedBox(height: 6),
          Text('${s.isAr ? 'المزود' : 'via'} ${_provider(s, p)}', style: mono(11, color: AppColors.decorativeMuted)),
        ],
      ]),
    );
  }
}
