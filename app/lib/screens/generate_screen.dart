import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../config.dart';
import '../l10n.dart';
import '../services/backend_builds.dart';
import '../theme.dart';
import '../widgets/gradient_button.dart';
import '../widgets/section_header.dart';
import '../widgets/spec_components.dart';

const discoverAsset = 'assets/data/discover_result.json';

/// Generate screen (after M3). Calls the live backend POST /api/v1/discover;
/// the URL defaults to the hosted Render service (kBackendBaseUrl) and stays
/// editable. Before the first live call it shows the last REAL run (GitHub
/// Actions run #1 of the discovery workflow), clearly labelled as a saved run.
///
/// While a new search runs, the previous banner and results clear immediately
/// and a "searching and filtering" card shows until the new result lands; the
/// live banner returns only with the new result. Each live idea card carries a
/// real Start build button (POST /api/v1/builds via [BackendBuilds]).
///
/// [discoverFetcher] and [builds] are injectable so widget tests never touch
/// the network.
class GenerateScreen extends StatefulWidget {
  const GenerateScreen({super.key, this.json, this.initialUrl = kBackendBaseUrl, this.discoverFetcher, this.builds});
  final String? json;
  final String initialUrl;

  /// (url) -> decoded discover response. Injectable for tests.
  final Future<Map<String, dynamic>> Function(Uri url)? discoverFetcher;
  final BackendBuilds? builds;

  @override
  State<GenerateScreen> createState() => _GenerateScreenState();
}

class _GenerateScreenState extends State<GenerateScreen> {
  late final TextEditingController _url = TextEditingController(text: widget.initialUrl);
  bool _busy = false;
  bool _startingBuild = false;
  String? _error;
  Map<String, dynamic>? _live;

  Future<Map<String, dynamic>> _saved() async =>
      jsonDecode(widget.json ?? await rootBundle.loadString(discoverAsset)) as Map<String, dynamic>;

  Future<void> _run(S s) async {
    final base = _url.text.trim();
    if (base.isEmpty) {
      setState(() => _error = s.isAr ? 'أدخل عنوان الخادم أولاً.' : 'Enter the backend URL first.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
      _live = null; // clear the previous banner and results immediately
    });
    try {
      final url = Uri.parse('${base.replaceAll(RegExp(r'/+$'), '')}/api/v1/discover');
      final Map<String, dynamic> data;
      if (widget.discoverFetcher != null) {
        data = await widget.discoverFetcher!(url);
      } else {
        final c = HttpClient()..connectionTimeout = const Duration(seconds: 10);
        final req = await c.postUrl(url);
        req.headers.contentType = ContentType.json;
        req.write(jsonEncode({'category': 'personal_organization', 'count': 2}));
        final res = await req.close().timeout(const Duration(minutes: 5));
        final body = await res.transform(utf8.decoder).join();
        if (res.statusCode != 200) throw HttpException('HTTP ${res.statusCode}: $body');
        data = jsonDecode(body) as Map<String, dynamic>;
      }
      setState(() => _live = data);
    } catch (e) {
      setState(() => _error = (s.isAr ? 'فشل الاتصال: ' : 'Request failed: ') + e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _startBuild(S s, Map<String, dynamic> idea) async {
    if (_startingBuild) return;
    setState(() => _startingBuild = true);
    final builds = widget.builds ?? BackendBuilds(baseUrl: _url.text.trim());
    try {
      await builds.start(idea);
      BuildsEvents.buildStarted(idea['name'] as String? ?? '');
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.buildStartQueued)));
      }
    } on BuildException catch (e) {
      if (mounted) {
        final msg = e.notConfigured
            ? s.buildStartNoToken
            : e.busy
                ? s.buildStartBusy
                : '${s.buildStartFailed}: ${e.detail}';
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('${s.buildStartFailed}: $e')));
      }
    } finally {
      if (mounted) setState(() => _startingBuild = false);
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
          final live = _live != null;
          return ListView(padding: const EdgeInsets.all(16), children: [
            PageHeader(
              title: s.generateTitle,
              subtitle: s.isAr ? 'شغّل الاكتشاف مع المدراء الثمانية.' : 'Run discovery with the 8 managers.',
              chip: _busy
                  ? (s.isAr ? 'يبحث' : 'SEARCHING')
                  : live
                      ? (s.isAr ? 'نتيجة حية' : 'LIVE')
                      : (s.isAr ? 'آخر تشغيل محفوظ' : 'SAVED RUN'),
            ),
            const SizedBox(height: 20),
            TextField(
              controller: _url,
              keyboardType: TextInputType.url,
              textDirection: TextDirection.ltr,
              decoration: InputDecoration(
                labelText: s.isAr ? 'عنوان الخادم' : 'Backend URL',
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
            if (_busy)
              _searchingCard(s)
            else if (d == null && snap.hasError)
              Text(s.resultUnreadable, style: const TextStyle(color: AppColors.textSecondary, height: 1.4))
            else if (d == null)
              const Center(child: CircularProgressIndicator())
            else ...[
              _banner(s, live),
              const SizedBox(height: 16),
              SectionHeader(numeral: 'I.', label: s.isAr ? 'الأفكار والنتائج' : 'IDEAS AND SCORES'),
              const SizedBox(height: 12),
              for (final r in _results(d)) ...[
                _safeCard(s, r, live),
                const SizedBox(height: 12),
              ],
            ],
          ]);
        },
      ))),
    );
  }

  Widget _searchingCard(S s) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Row(children: [
        const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)),
        const SizedBox(width: 12),
        Expanded(child: Text(s.searchingLabel, style: mono(13, color: AppColors.textSecondary))),
      ]),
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

  /// Result list from a discover response; a missing or malformed list is an
  /// empty list, never a crash.
  static List<Map<String, dynamic>> _results(Map<String, dynamic> d) {
    final raw = d['results'];
    if (raw is! List) return const [];
    return [for (final r in raw) if (r is Map<String, dynamic>) r];
  }

  static Map<String, dynamic>? _map(Object? v) => v is Map<String, dynamic> ? v : null;

  static String _text(Object? v, [String fallback = '']) => v is String ? v : (v == null ? fallback : '$v');

  /// One bad result must never blank the whole screen: if drawing a card
  /// throws for any reason, show a small readable placeholder for that card.
  Widget _safeCard(S s, Map<String, dynamic> r, bool live) {
    try {
      return _card(s, r, live);
    } catch (_) {
      return _cardShell(Text(s.resultUnreadable, style: const TextStyle(color: AppColors.textSecondary, height: 1.4)));
    }
  }

  Widget _cardShell(Widget child) => Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppColors.border),
        ),
        child: child,
      );

  Widget _card(S s, Map<String, dynamic> r, bool live) {
    final idea = _map(r['idea']) ?? const <String, dynamic>{};
    final eval = _map(r['evaluation']);
    // The backend sends "score": null (HTTP 200) when a manager failed and no
    // score could be computed from partial data. That is a normal result.
    final sc = _map(eval?['score']);
    final name = _text(idea['name'], '?');
    final label = _text(_map(sc?['band_label'])?[s.isAr ? 'ar' : 'en']);
    final competitors = idea['competitors'] is List ? (idea['competitors'] as List).join(', ') : '';
    return _cardShell(Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Row(children: [
        Expanded(child: Text(name, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600))),
        if (sc != null) Text(s.digitsText('${sc['overall']}/100'), style: mono(16, color: AppColors.copper)),
      ]),
      const SizedBox(height: 4),
      if (sc != null)
        Text(label, style: mono(12, color: AppColors.ok))
      else
        Text(s.noScoreLine(_text(eval?['status'], '-')), style: mono(12, color: AppColors.degraded)),
      const SizedBox(height: 8),
      Text(_text(idea['description']), style: const TextStyle(color: AppColors.textSecondary, height: 1.4)),
      if (sc != null) ...[
        const SizedBox(height: 8),
        Text('${s.isAr ? 'ثقة الأدلة' : 'Evidence confidence'}: ${s.digitsText('${sc['evidence_confidence']}')}',
            style: mono(11, color: AppColors.decorativeMuted)),
      ],
      const SizedBox(height: 4),
      Text('${s.isAr ? 'المنافسون' : 'Competitors'}: $competitors', style: mono(11, color: AppColors.decorativeMuted)),
      // A build needs a scored idea; an unscored (blocked) one cannot start.
      if (live && sc != null) ...[
        const SizedBox(height: 12),
        GradientButton(
          key: Key('start-build-$name'),
          onPressed: _startingBuild ? () {} : () => _startBuild(s, idea),
          icon: _startingBuild ? Icons.hourglass_top : Icons.build,
          label: s.builderStart,
        ),
      ],
    ]));
  }
}
