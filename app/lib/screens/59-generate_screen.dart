import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../l10n.dart';
import '../theme.dart';
import '../widgets/gradient_button.dart';
import '../widgets/section_header.dart';
import '../widgets/spec_components.dart';

const discoverAsset = 'assets/data/discover_result.json';

/// Generate screen (after M3). Calls the backend POST /api/v1/discover when a
/// backend URL is set. No backend is hosted yet, so by default it says "not
/// connected" and shows the last REAL run (GitHub Actions run #1 of the
/// discovery workflow), clearly labelled as a saved run.
class GenerateScreen extends StatefulWidget {
  const GenerateScreen({super.key, this.json, this.initialUrl = ''});
  final String? json;
  final String initialUrl;

  @override
  State<GenerateScreen> createState() => _GenerateScreenState();
}

class _GenerateScreenState extends State<GenerateScreen> {
  late final TextEditingController _url = TextEditingController(text: widget.initialUrl);
  bool _busy = false;
  String? _error;
  Map<String, dynamic>? _live;

  Future<Map<String, dynamic>> _saved() async =>
      jsonDecode(widget.json ?? await rootBundle.loadString(discoverAsset)) as Map<String, dynamic>;

  Future<void> _run(S s) async {
    final base = _url.text.trim();
    if (base.isEmpty) {
      setState(() => _error = s.isAr ? 'غير متصل: لا يوجد خادم مضبوط. أدخل عنوان الخادم أو شغّل مسار الاكتشاف على GitHub.' : 'Not connected: no backend URL set. Enter a backend URL or run the discovery workflow on GitHub.');
      return;
    }
    setState(() { _busy = true; _error = null; });
    try {
      final c = HttpClient()..connectionTimeout = const Duration(seconds: 10);
      final req = await c.postUrl(Uri.parse('${base.replaceAll(RegExp(r'/+$'), '')}/api/v1/discover'));
      req.headers.contentType = ContentType.json;
      req.write(jsonEncode({'category': 'personal_organization', 'count': 2}));
      final res = await req.close().timeout(const Duration(minutes: 5));
      final body = await res.transform(utf8.decoder).join();
      if (res.statusCode != 200) throw HttpException('HTTP ${res.statusCode}: $body');
      setState(() => _live = jsonDecode(body) as Map<String, dynamic>);
    } catch (e) {
      setState(() => _error = (s.isAr ? 'فشل الاتصال: ' : 'Request failed: ') + e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Scaffold(
      extendBodyBehindAppBar: true,
      appBar: AppBar(backgroundColor: Colors.transparent, scrolledUnderElevation: 0, toolbarHeight: 44),
      body: GlowBackground(child: SafeArea(child: FutureBuilder<Map<String, dynamic>>(
        future: _saved(),
        builder: (context, snap) {
          final d = _live ?? snap.data;
          return ListView(padding: const EdgeInsets.all(16), children: [
            PageHeader(
              title: s.generateTitle,
              subtitle: s.isAr ? 'شغّل الاكتشاف مع المدراء الثمانية.' : 'Run discovery with the 8 managers.',
              chip: _live != null ? (s.isAr ? 'نتيجة حية' : 'LIVE') : (s.isAr ? 'آخر تشغيل محفوظ' : 'SAVED RUN'),
            ),
            const SizedBox(height: 20),
            TextField(
              controller: _url,
              keyboardType: TextInputType.url,
              textDirection: TextDirection.ltr,
              decoration: InputDecoration(
                labelText: s.isAr ? 'عنوان الخادم (اختياري)' : 'Backend URL (optional)',
                hintText: 'https://...',
                filled: true,
                fillColor: AppColors.surface,
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: const BorderSide(color: AppColors.border)),
                enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: const BorderSide(color: AppColors.border)),
              ),
            ),
            const SizedBox(height: 12),
            GradientButton(
              onPressed: _busy ? () {} : () => _run(s),
              icon: _busy ? Icons.hourglass_top : Icons.auto_awesome,
              label: _busy ? (s.isAr ? 'جارٍ العمل…' : 'Working…') : s.generateTitle,
            ),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AppColors.failed.withValues(alpha: 0.10),
                  border: Border.all(color: AppColors.failed.withValues(alpha: 0.45)),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Text(_error!, style: const TextStyle(height: 1.4)),
              ),
            ],
            const SizedBox(height: 20),
            if (d == null)
              const Center(child: CircularProgressIndicator())
            else ...[
              _banner(s, _live != null),
              const SizedBox(height: 16),
              SectionHeader(numeral: 'I.', label: s.isAr ? 'الأفكار والنتائج' : 'IDEAS AND SCORES'),
              const SizedBox(height: 12),
              for (final r in (d['results'] as List).cast<Map<String, dynamic>>()) ...[
                _card(s, r),
                const SizedBox(height: 12),
              ],
            ],
          ]);
        },
      ))),
    );
  }

  Widget _banner(S s, bool live) {
    final col = live ? AppColors.ok : AppColors.degraded;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: col.withValues(alpha: 0.10),
        border: Border.all(color: col.withValues(alpha: 0.45)),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Text(
        live
            ? (s.isAr ? 'نتيجة حية من الخادم' : 'LIVE result from the backend')
            : (s.isAr ? 'آخر تشغيل حقيقي محفوظ (GitHub Actions، تشغيل رقم 1). ليس اتصالاً حياً بالخادم.' : 'SAVED real run (GitHub Actions run #1). Not a live backend connection.'),
        style: mono(12, color: col).copyWith(letterSpacing: s.isAr ? 0 : 0.4),
      ),
    );
  }

  Widget _card(S s, Map<String, dynamic> r) {
    final idea = r['idea'] as Map<String, dynamic>;
    final sc = (r['evaluation'] as Map<String, dynamic>)['score'] as Map<String, dynamic>;
    final label = (sc['band_label'] as Map<String, dynamic>)[s.isAr ? 'ar' : 'en'] as String;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(idea['name'] as String, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600))),
          Text(s.digitsText('${sc['overall']}/100'), style: mono(16, color: AppColors.copper)),
        ]),
        const SizedBox(height: 4),
        Text(label, style: mono(12, color: AppColors.ok)),
        const SizedBox(height: 8),
        Text(idea['description'] as String, style: const TextStyle(color: AppColors.textSecondary, height: 1.4)),
        const SizedBox(height: 8),
        Text('${s.isAr ? 'ثقة الأدلة' : 'Evidence confidence'}: ${s.digitsText('${sc['evidence_confidence']}')}',
            style: mono(11, color: AppColors.decorativeMuted)),
        const SizedBox(height: 4),
        Text('${s.isAr ? 'المنافسون' : 'Competitors'}: ${(idea['competitors'] as List).join(', ')}',
            style: mono(11, color: AppColors.decorativeMuted)),
      ]),
    );
  }
}
