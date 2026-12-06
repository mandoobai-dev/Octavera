import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../l10n.dart';
import '../theme.dart';
import '../widgets/section_header.dart';
import '../widgets/spec_components.dart';
import '../services/backend_builds.dart';
import '../services/saved_ideas.dart';
import 'generate_screen.dart';

/// Screen 2 of 15: idea discovery. Shows the ranked ideas of the last REAL
/// discovery run saved in the app (no live backend yet), with filter chips,
/// an idea input and expandable idea cards.
class IdeasScreen extends StatefulWidget {
  const IdeasScreen({super.key, this.json});
  final String? json;

  @override
  State<IdeasScreen> createState() => _IdeasScreenState();
}

class _IdeasScreenState extends State<IdeasScreen> {
  int _filter = 0; // 0 all, 1 approved, 2 rejected
  String? _loadError;
  late Future<List<Map<String, dynamic>>> _future = _load();
  final _input = TextEditingController();
  final _open = <String>{};

  Future<List<Map<String, dynamic>>> _load() async {
    // An injected payload (tests) wins. Otherwise read every idea the backend
    // has stored, so approved and rejected ideas survive leaving the screen.
    List<Map<String, dynamic>> rows;
    if (widget.json != null) {
      final d = jsonDecode(widget.json!) as Map<String, dynamic>;
      rows = (d['results'] as List).cast<Map<String, dynamic>>().toList();
    } else {
      try {
        final d = await BackendBuilds().ideas();
        rows = [for (final r in (d['results'] as List? ?? const [])) if (r is Map<String, dynamic>) r];
        _loadError = null;
      } catch (e) {
        _loadError = e.toString();
        rows = [];
      }
    }
    rows = rows.where((r) => r['idea'] is Map && r['evaluation'] is Map && (r['evaluation'] as Map)['score'] is Map).toList();
    rows.sort((a, b) => _score(b).compareTo(_score(a)));
    return rows;
  }

  static int _score(Map<String, dynamic> r) => ((r['evaluation'] as Map)['score'] as Map)['overall'] as int;

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return FutureBuilder<List<Map<String, dynamic>>>(
      future: _future,
      builder: (context, snap) {
        final rows = (snap.data ?? []).where((r) {
          final ok = (r['evaluation'] as Map)['status'] == 'approved';
          return _filter == 0 || (_filter == 1 ? ok : !ok);
        }).toList();
        return RefreshIndicator(
          onRefresh: () async {
            setState(() => _future = _load());
            await _future;
          },
          child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            PageHeader(
              title: s.navIdeas,
              subtitle: s.isAr ? 'الأفكار مرتبة حسب النتيجة المحسوبة.' : 'Ideas ranked by their computed score.',
            ),
            const SizedBox(height: 20),
            TextField(
              controller: _input,
              minLines: 1,
              maxLines: 3,
              textInputAction: TextInputAction.search,
              onSubmitted: (t) => Navigator.of(context).push(MaterialPageRoute<void>(
                  builder: (_) => GenerateScreen(initialText: t.trim()))),
              decoration: InputDecoration(
                hintText: s.isAr ? 'اكتب فكرة أو فئة للاكتشاف' : 'Type an idea or category to discover',
                filled: true,
                fillColor: AppColors.surface,
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: const BorderSide(color: AppColors.border)),
                enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: const BorderSide(color: AppColors.border)),
                suffixIcon: IconButton(
                  icon: const Icon(Icons.auto_awesome, color: AppColors.copper),
                  tooltip: s.generateTitle,
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(
                      builder: (_) => GenerateScreen(initialText: _input.text.trim()))),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Wrap(spacing: 8, runSpacing: 8, children: [
              for (final e in [(0, s.chipAll), (1, s.chipApproved), (2, s.isAr ? 'المرفوضة' : 'Rejected')])
                GestureDetector(onTap: () => setState(() => _filter = e.$1), child: PillChip(label: e.$2, selected: _filter == e.$1)),
            ]),
            const SizedBox(height: 24),
            SectionHeader(numeral: 'I.', label: s.isAr ? 'الأفكار المرتبة' : 'Ranked ideas'),
            const SizedBox(height: 12),
            if (snap.data == null) Text(s.isAr ? 'جارٍ التحميل…' : 'Loading…', style: const TextStyle(color: AppColors.textSecondary)),
            if (_loadError != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Text(
                  s.isAr ? 'تعذر جلب الأفكار من الخادم. اسحب للأسفل لإعادة المحاولة.' : 'Could not load ideas from the backend. Pull down to retry.',
                  style: const TextStyle(color: AppColors.textSecondary),
                ),
              ),
            if (snap.data != null && rows.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 24),
                child: Text(s.isAr ? 'لا توجد أفكار في هذا الفلتر.' : 'No ideas in this filter.', style: const TextStyle(color: AppColors.textSecondary)),
              ),
            for (var i = 0; i < rows.length; i++) ...[
              _IdeaTile(rank: i + 1, row: rows[i], open: _open.contains(rows[i]['idea']['name']), onTap: () => setState(() {
                final n = rows[i]['idea']['name'] as String;
                _open.contains(n) ? _open.remove(n) : _open.add(n);
              })),
              const SizedBox(height: 12),
            ],
            Text(
              s.isAr ? 'كل الأفكار المخزّنة على الخادم، المعتمدة والمرفوضة. اسحب للأسفل للتحديث.' : 'Every idea stored on the backend, approved and rejected. Pull down to refresh.',
              style: mono(11, color: AppColors.labelMuted),
            ),
          ],
          ),
        );
      },
    );
  }
}

class _IdeaTile extends StatelessWidget {
  const _IdeaTile({required this.rank, required this.row, required this.open, required this.onTap});
  final int rank;
  final Map<String, dynamic> row;
  final bool open;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    final idea = row['idea'] as Map<String, dynamic>;
    final sc = (row['evaluation'] as Map)['score'] as Map<String, dynamic>;
    final band = sc['band'] as String;
    final color = statusColor(band == 'exceptional' || band == 'strong' ? 'ok' : band == 'good' ? 'degraded' : 'failed');
    final label = (sc['band_label'] as Map<String, dynamic>)[s.isAr ? 'ar' : 'en'] as String;
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(16),
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(color: AppColors.surface, border: Border.all(color: AppColors.border), borderRadius: BorderRadius.circular(16)),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(children: [
                Container(
                  width: 40,
                  height: 40,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(color: AppColors.copper.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(12), border: Border.all(color: AppColors.copper.withValues(alpha: 0.45))),
                  child: Text(s.digits(rank), style: mono(16, color: AppColors.copper, weight: FontWeight.w700)),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(idea['name'] as String, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                    const SizedBox(height: 2),
                    Text(label, style: TextStyle(fontSize: 12, color: color)),
                  ]),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(color: color.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(10), border: Border.all(color: color.withValues(alpha: 0.45))),
                  child: Text(s.digits(sc['overall'] as num), style: mono(15, color: color, weight: FontWeight.w700)),
                ),
                Icon(open ? Icons.expand_less : Icons.expand_more, color: AppColors.textSecondary),
              ]),
              if (open) ...[
                const SizedBox(height: 14),
                _field(s.isAr ? 'المشكلة' : 'PROBLEM', idea['problem'] as String),
                _field(s.isAr ? 'الجمهور' : 'AUDIENCE', idea['audience'] as String),
                _field(s.isAr ? 'التميز' : 'DIFFERENTIATION', idea['differentiation'] as String),
                _field(s.isAr ? 'ثقة الأدلة' : 'EVIDENCE CONFIDENCE', s.digitsText('${sc['evidence_confidence']}')),
                ..._evidence(s, idea),
                Align(
                  alignment: AlignmentDirectional.centerStart,
                  child: TextButton.icon(
                    key: Key('save-idea-${idea['name']}'),
                    icon: const Icon(Icons.bookmark_border, color: AppColors.copper),
                    label: Text(s.isAr ? 'حفظ الفكرة' : 'Save idea', style: const TextStyle(color: AppColors.copper)),
                    onPressed: () async {
                      final added = await savedIdeas.save(idea);
                      if (!context.mounted) return;
                      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(added ? s.ideaSaved : s.ideaAlreadySaved)));
                    },
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  /// Evidence rows (link, quote, date) written by code from real findings.
  /// An idea without any says so plainly instead of hiding the gap.
  List<Widget> _evidence(S s, Map<String, dynamic> idea) {
    final raw = idea['evidence'];
    final rows = raw is List ? raw.whereType<Map>().toList() : <Map>[];
    if (rows.isEmpty) {
      return [_field(s.isAr ? 'الدليل' : 'EVIDENCE', s.isAr ? 'لا يوجد دليل مرتبط بهذه الفكرة.' : 'No linked evidence for this idea.')];
    }
    return [
      for (final e in rows.take(5))
        _field(
          s.isAr ? 'دليل · ${e['date'] ?? ''}' : 'EVIDENCE · ${e['date'] ?? ''}',
          '"${e['quote'] ?? ''}"\n${e['url'] ?? ''}',
        ),
    ];
  }

  Widget _field(String label, String value) => Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label, style: mono(10, color: AppColors.decorativeMuted)),
          const SizedBox(height: 3),
          Text(value, style: const TextStyle(fontSize: 14, height: 1.4, color: AppColors.textSecondary)),
        ]),
      );
}
