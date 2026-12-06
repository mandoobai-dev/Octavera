import 'package:flutter/material.dart';

import '../l10n.dart';
import '../services/backend_builds.dart';
import '../theme.dart';
import '../widgets/manager_card.dart';
import '../widgets/section_header.dart';
import '../widgets/spec_components.dart';
import 'collaboration_screen.dart';

/// Screen 5 of 15: the eight AI managers (plan sec. 3).
///
/// Every value shown comes from the backend's last real run record
/// (/api/v1/runs/latest). Nothing is sample data: with no run yet, or when the
/// backend cannot be reached, the screen says so instead of showing results.
class ManagersScreen extends StatefulWidget {
  const ManagersScreen({super.key});

  @override
  State<ManagersScreen> createState() => _ManagersScreenState();
}

class _ManagersScreenState extends State<ManagersScreen> {
  static const _keys = [
    'innovation',
    'market_research',
    'business',
    'cto',
    'creative',
    'development',
    'qa_security',
    'ceo',
  ];

  static const _tints = [
    AppColors.copper,
    Color(0xFFD05AA6),
    AppColors.blue,
    AppColors.violet,
    AppColors.degraded,
    AppColors.info,
    AppColors.ok,
    AppColors.copperMid,
  ];

  Map<String, dynamic>? _run;
  String? _problem; // 'none' = no run yet, otherwise a short error text
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final r = await BackendBuilds().latestRun();
      if (!mounted) return;
      setState(() {
        _run = r;
        _problem = null;
        _loading = false;
      });
    } on BuildException catch (e) {
      if (!mounted) return;
      setState(() {
        _run = null;
        _problem = e.notFound ? 'none' : e.detail;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _run = null;
        _problem = '$e';
        _loading = false;
      });
    }
  }

  String _ago(num? at, bool ar) {
    if (at == null) return ar ? 'لم يعمل بعد' : 'never';
    final d = DateTime.now().difference(DateTime.fromMillisecondsSinceEpoch(at.toInt() * 1000));
    if (d.inMinutes < 1) return ar ? 'الآن' : 'just now';
    if (d.inMinutes < 60) return ar ? 'قبل ${d.inMinutes} دقيقة' : '${d.inMinutes} min ago';
    if (d.inHours < 48) return ar ? 'قبل ${d.inHours} ساعة' : '${d.inHours} h ago';
    return ar ? 'قبل ${d.inDays} يوم' : '${d.inDays} d ago';
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    final ar = s.isAr;
    final managers = (_run?['managers'] as Map?)?.cast<String, dynamic>() ?? const <String, dynamic>{};
    final runStatus = _run?['status'] as String?;
    String note;
    if (_loading) {
      note = ar ? 'جاري التحميل...' : 'Loading...';
    } else if (_problem == 'none') {
      note = ar ? 'ما في تشغيل حقيقي بعد. شغّل تقييم فكرة وبتظهر النتائج هون.' : 'No real run yet. Evaluate an idea and results appear here.';
    } else if (_problem != null) {
      note = ar ? 'تعذر الوصول للخادم: $_problem' : 'Could not reach the backend: $_problem';
    } else {
      final subj = '${_run?['subject'] ?? ''}';
      final ok = _run?['managers_ok'] ?? 0;
      final total = _run?['managers_total'] ?? 8;
      final label = switch (runStatus) {
        'complete' => ar ? 'اكتمل' : 'complete',
        'partial' => ar ? 'جزئي' : 'partial',
        _ => ar ? 'فشل' : 'failed',
      };
      note = ar
          ? 'آخر تشغيل حقيقي: $label ($ok من $total مدراء نجحوا)، ${_ago(_run?['at'] as num?, true)}${subj.isEmpty ? '' : '. الموضوع: «$subj»'}'
          : 'Last real run: $label ($ok of $total managers ok), ${_ago(_run?['at'] as num?, false)}${subj.isEmpty ? '' : '. Subject: "$subj"'}';
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        physics: const AlwaysScrollableScrollPhysics(),
        children: [
          PageHeader(title: s.managersHead, subtitle: s.managersSub),
          const SizedBox(height: 12),
          Text(note, style: const TextStyle(fontSize: 13, color: AppColors.textSecondary)),
          const SizedBox(height: 16),
          OutlinedButton.icon(
            onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CollaborationScreen())),
            icon: const Icon(Icons.forum_outlined),
            label: Text(ar ? 'عرض تشغيل حقيقي (سجل التعاون)' : 'View live run (collaboration log)'),
          ),
          const SizedBox(height: 20),
          SectionHeader(numeral: 'I.', label: s.managersTitle),
          const SizedBox(height: 16),
          for (var i = 0; i < _keys.length; i++) ...[
            _card(s, i, (managers[_keys[i]] as Map?)?.cast<String, dynamic>()),
            const SizedBox(height: 12),
          ],
        ],
      ),
    );
  }

  Widget _card(S s, int i, Map<String, dynamic>? m) {
    final ar = s.isAr;
    final raw = m?['status'] as String?;
    final key = switch (raw) {
      'ok' => 'ok',
      'failed' => 'failed',
      _ => 'idle',
    };
    var text = switch (raw) {
      'ok' => s.statusLabel('ok'),
      'failed' => s.statusLabel('failed'),
      'not_run' => ar ? 'لم يعمل' : 'Not run',
      _ => s.statusLabel('idle'),
    };
    final providers = (m?['providers'] as Map?)?.keys.join(', ') ?? '';
    final models = (m?['models'] as List?)?.join(', ') ?? '';
    final err = m?['error'] as String?;
    var provider = providers.isEmpty ? (ar ? 'غير معروف' : 'unknown') : (models.isEmpty ? providers : '$providers: $models');
    if (raw == 'failed' && err != null) provider = err.length > 90 ? err.substring(0, 90) : err;
    final ms = (m?['avg_ms'] as num?)?.toInt() ?? 0;
    final tokens = (m?['tokens'] as num?)?.toInt() ?? 0;
    final last = m == null || raw == 'not_run'
        ? (ar ? 'لم يعمل بعد' : 'never')
        : '${_ago(_run?['at'] as num?, ar)}${ms > 0 ? ' · ${ms}ms' : ''}${tokens > 0 ? ' · $tokens tok' : ''}';
    return ManagerCard(
      number: i + 1,
      tint: _tints[i],
      name: s.managerName(_keys[i]),
      role: s.managerRole(_keys[i]),
      statusKey: key,
      statusText: text,
      providerLabel: s.providerLabel,
      provider: provider,
      lastRunLabel: s.lastRunLabel,
      lastRun: last,
    );
  }
}
