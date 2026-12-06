import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../config.dart';
import '../services/backend_builds.dart';
import '../l10n.dart';
import '../main.dart' show localeNotifier;
import '../theme.dart';
import '../widgets/section_header.dart';
import '../widgets/spec_components.dart';
import 'generate_screen.dart' show discoverAsset;

Widget _route(Widget child) => Scaffold(
      extendBodyBehindAppBar: true,
      appBar: AppBar(backgroundColor: Colors.transparent, scrolledUnderElevation: 0, toolbarHeight: 44),
      body: GlowBackground(child: SafeArea(child: child)),
    );

/// Providers screen (M8 step c, group 4). The fallback chain is the real one
/// from backend/octavera/providers (owner ruling Dec 4). The usage numbers
/// are aggregated from the saved discovery run (assets/data/discover_result.json).
class ProvidersScreen extends StatelessWidget {
  const ProvidersScreen({super.key, this.json});
  final String? json;

  // Real chain order from backend/octavera/providers/__init__.py and
  // openai_compat.py CHAIN_SPECS: Gemini free Flash-Lite first, then the
  // free OpenAI-compatible chain, then optional NVIDIA, then local Ollama.
  static const _chain = [
    ('Gemini', 'free Flash-Lite'),
    ('Groq', 'openai/gpt-oss-120b'),
    ('Cloudflare Workers AI', '@cf/meta/llama-3.3-70b-instruct-fp8-fast'),
    ('OpenRouter', 'meta-llama/llama-3.3-70b-instruct:free'),
    ('NVIDIA NIM', 'meta/llama-3.3-70b-instruct (optional)'),
    ('Ollama', 'local model'),
  ];

  Future<Map<String, List<int>>> _usage() async {
    final d = jsonDecode(json ?? await rootBundle.loadString(discoverAsset)) as Map<String, dynamic>;
    final agg = <String, List<int>>{};
    for (final u in (d['usage'] as List).cast<Map<String, dynamic>>()) {
      final p = u['provider'] as String;
      agg.putIfAbsent(p, () => [0, 0]);
      agg[p]![0] += 1;
      agg[p]![1] += u['tokens'] as int;
    }
    return agg;
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return _route(
      FutureBuilder<Map<String, List<int>>>(
        future: _usage(),
        builder: (context, snap) {
          final usage = snap.data;
          return ListView(padding: const EdgeInsets.all(16), children: [
            PageHeader(title: s.drawerProviders, subtitle: s.providersSub, chip: s.savedRunTag),
            const SizedBox(height: 20),
            SectionHeader(numeral: 'I.', label: s.chainLabel),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(children: [
                for (var i = 0; i < _chain.length; i++)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Row(children: [
                      Container(
                        width: 26,
                        height: 26,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: AppColors.copper.withValues(alpha: 0.14),
                          border: Border.all(color: AppColors.copper.withValues(alpha: 0.4)),
                        ),
                        child: Text(s.digits(i + 1), style: mono(12, color: AppColors.copper)),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text(_chain[i].$1, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
                          Directionality(
                            textDirection: TextDirection.ltr,
                            child: Text(_chain[i].$2, style: mono(10, color: AppColors.labelMuted)),
                          ),
                        ]),
                      ),
                    ]),
                  ),
              ]),
            ),
            const SizedBox(height: 12),
            _note(s.providerFallbackNote, AppColors.textSecondary),
            const SizedBox(height: 4),
            _note(s.providerKeysNote, AppColors.textSecondary),
            const SizedBox(height: 20),
            SectionHeader(numeral: 'II.', label: s.lastRunUsage),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.border),
              ),
              child: usage == null
                  ? const Center(child: CircularProgressIndicator())
                  : Column(children: [
                      for (final e in usage.entries)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: Row(children: [
                            const Icon(Icons.hub_outlined, size: 18, color: AppColors.copper),
                            const SizedBox(width: 10),
                            Expanded(child: Text(e.key, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600))),
                            Text(s.callsLine(e.value[0], e.value[1]), style: mono(11, color: AppColors.textSecondary)),
                          ]),
                        ),
                    ]),
            ),
            const SizedBox(height: 12),
            _note(s.providerLiveNote, AppColors.degraded),
            const _PrivacySection(),
          ]);
        },
      ),
    );
  }

  Widget _note(String text, Color color) => Padding(
        padding: const EdgeInsets.only(bottom: 4),
        child: Text(text, style: TextStyle(fontSize: 12, color: color, height: 1.4)),
      );
}

/// Privacy line per provider (Batch 1), from the backend registry
/// (/api/v1/providers/registry): may the free tier use content for training,
/// with the provider's terms link and the check date. Shows nothing when the
/// backend cannot be reached. "Unconfirmed" means the terms were not read.
class _PrivacySection extends StatefulWidget {
  const _PrivacySection();
  @override
  State<_PrivacySection> createState() => _PrivacySectionState();
}

class _PrivacySectionState extends State<_PrivacySection> {
  List<Map<String, dynamic>>? _rows;
  String _checked = '';

  @override
  void initState() {
    super.initState();
    BackendBuilds().providersRegistry().then((r) {
      if (!mounted) return;
      setState(() {
        _checked = '${r['checked'] ?? ''}';
        _rows = [for (final e in (r['providers'] as List? ?? const [])) if (e is Map) e.cast<String, dynamic>()];
      });
    }).catchError((Object _) {});
  }

  @override
  Widget build(BuildContext context) {
    final rows = _rows;
    if (rows == null || rows.isEmpty) return const SizedBox.shrink();
    final s = S.of(context);
    final ar = s.isAr;
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const SizedBox(height: 20),
      SectionHeader(numeral: 'III.', label: ar ? 'الخصوصية لكل مزوّد' : 'PRIVACY PER PROVIDER'),
      const SizedBox(height: 12),
      for (final r in rows)
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: AppColors.border),
            ),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                Expanded(child: Text('${r['provider']}', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600))),
                Text(r['configured'] == true ? (ar ? 'مستخدم' : 'in use') : (ar ? 'غير مستخدم' : 'not in use'),
                    style: mono(10, color: AppColors.textSecondary)),
              ]),
              const SizedBox(height: 6),
              Text('${(r['privacy'] as Map?)?[ar ? 'note_ar' : 'note_en'] ?? (ar ? 'غير مؤكد' : 'Unconfirmed')}',
                  style: const TextStyle(fontSize: 12, color: AppColors.textSecondary, height: 1.4)),
              if ('${(r['privacy'] as Map?)?['source'] ?? ''}'.isNotEmpty) ...[
                const SizedBox(height: 4),
                Directionality(
                  textDirection: TextDirection.ltr,
                  child: Text('${(r['privacy'] as Map)['source']}', style: mono(10, color: AppColors.labelMuted)),
                ),
              ],
            ]),
          ),
        ),
      Text(ar ? 'تاريخ الفحص: $_checked. لا تحط بيانات شخصية بأي فكرة.' : 'Checked: $_checked. Do not put personal data in an idea.',
          style: const TextStyle(fontSize: 12, color: AppColors.textSecondary)),
    ]);
  }
}

/// Settings screen (M8 step c, group 4). Language switching is real and works
/// today; the backend card is a LIVE health check against the hosted service;
/// the rest is honest info (dark-only theme, debug signing, app version from
/// pubspec).
class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return _route(
      ListView(padding: const EdgeInsets.all(16), children: [
        PageHeader(title: s.drawerSettings, subtitle: s.settingsSub),
        const SizedBox(height: 20),
        SectionHeader(numeral: 'I.', label: s.drawerLanguage.toUpperCase()),
        const SizedBox(height: 12),
        ValueListenableBuilder<Locale>(
          valueListenable: localeNotifier,
          builder: (context, locale, _) => Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: AppColors.border),
            ),
            child: Row(children: [
              Expanded(
                child: GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTap: () => localeNotifier.value = const Locale('en'),
                  child: _langOption('English', locale.languageCode == 'en'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTap: () => localeNotifier.value = const Locale('ar'),
                  child: _langOption('العربية', locale.languageCode == 'ar'),
                ),
              ),
            ]),
          ),
        ),
        const SizedBox(height: 20),
        SectionHeader(numeral: 'II.', label: s.backendLabel),
        const SizedBox(height: 12),
        const BackendHealthCard(),
        const SizedBox(height: 20),
        SectionHeader(numeral: 'III.', label: s.keysLabel),
        const SizedBox(height: 12),
        const ProviderKeysCard(),
        const SizedBox(height: 20),
        SectionHeader(numeral: 'IV.', label: s.appVersionLabel),
        const SizedBox(height: 12),
        _infoCard('${s.appTitle} ${s.digitsText(kAppVersion)}'),
      ]),
    );
  }

  Widget _langOption(String label, bool selected) => Container(
        height: 48,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: selected ? AppColors.copper.withValues(alpha: 0.16) : AppColors.surfaceRaised,
          border: Border.all(color: selected ? AppColors.copper : AppColors.border),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Text(label, style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: selected ? AppColors.copper : AppColors.textSecondary)),
      );

  Widget _infoCard(String text) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppColors.border),
        ),
        child: Text(text, style: const TextStyle(fontSize: 14, height: 1.4)),
      );
}

/// Injectable health check for the Settings backend card: returns the backend
/// version string when the service answers /health, null otherwise. Tests
/// replace it with a stub so no test makes a real network call.
Future<String?> Function() backendHealthChecker = defaultBackendHealthCheck;

Future<String?> defaultBackendHealthCheck() async {
  try {
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 8);
    final req = await client.getUrl(Uri.parse('$kBackendBaseUrl/health'));
    final res = await req.close().timeout(const Duration(seconds: 8));
    final body = await res.transform(utf8.decoder).join();
    client.close();
    if (res.statusCode != 200) return null;
    final v = (jsonDecode(body) as Map<String, dynamic>)['version'];
    return v is String && v.isNotEmpty ? v : 'ok';
  } catch (_) {
    return null;
  }
}

/// Live backend status card (Settings > BACKEND). Really pings /health.
class BackendHealthCard extends StatelessWidget {
  const BackendHealthCard({super.key});

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return FutureBuilder<String?>(
      future: backendHealthChecker(),
      builder: (context, snap) {
        final checking = snap.connectionState != ConnectionState.done;
        final live = !checking && snap.data != null;
        final color = live ? AppColors.ok : AppColors.degraded;
        final text = checking
            ? s.backendChecking
            : live
                ? s.backendLiveOk(snap.data!)
                : s.backendUnreachable;
        return Container(
          width: double.infinity,
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: color.withValues(alpha: 0.45)),
          ),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(text, style: TextStyle(fontSize: 14, height: 1.4, color: color)),
            const SizedBox(height: 4),
            Text(kBackendBaseUrl,
                textDirection: TextDirection.ltr,
                style: mono(11, color: AppColors.textSecondary)),
          ]),
        );
      },
    );
  }
}

/// Logs screen: the latest real build from the backend (stage, detail, run
/// link). A saved payload can be injected for tests.
class LogsScreen extends StatelessWidget {
  const LogsScreen({super.key, this.json});
  final String? json;

  /// An injected payload (tests) wins. Otherwise the log is the real latest
  /// build from the backend; no build yet gives an empty map.
  Future<Map<String, dynamic>> _load() async {
    if (json != null) return jsonDecode(json!) as Map<String, dynamic>;
    if (!backendScreensLive) return const <String, dynamic>{};
    try {
      final st = await BackendBuilds().latest();
      final url = (st['run_url'] ?? '') as String;
      return {
        'app': (st['idea_name'] ?? '') as String,
        'run': url.isEmpty ? (st['id'] ?? '') as String : url.split('/').last,
        'live': true,
        'log': <String>[
          'stage: ${st['stage'] ?? ''}',
          if ((st['detail'] ?? '') != '') 'detail: ${st['detail']}',
          if (url.isNotEmpty) 'run: $url',
          if ((st['sha256'] ?? '') != '') 'sha256: ${st['sha256']}',
        ],
        'source': 'Latest real build on the backend (GitHub Actions).',
      };
    } catch (_) {
      return const <String, dynamic>{};
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return _route(
      FutureBuilder<Map<String, dynamic>>(
        future: _load(),
        builder: (context, snap) {
          final b = snap.data;
          return ListView(padding: const EdgeInsets.all(16), children: [
            PageHeader(title: s.drawerLogs, subtitle: s.logsSub, chip: (b != null && b['live'] == true) ? null : s.savedRunTag),
            const SizedBox(height: 20),
            if (b == null)
              const Center(child: CircularProgressIndicator())
            else if (b.isEmpty)
              Text(s.progressEmpty, style: const TextStyle(color: AppColors.textSecondary, height: 1.5))
            else ...[
              Row(children: [
                Expanded(child: Text(b['app'] as String, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600))),
                Text('${s.runIdLabel} ${s.digitsText(b['run'] as String)}', style: mono(11, color: AppColors.labelMuted)),
              ]),
              const SizedBox(height: 12),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: AppColors.border),
                ),
                child: Directionality(
                  textDirection: TextDirection.ltr,
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    for (final line in b['log'] as List)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: Text(line as String, style: mono(11, color: AppColors.textSecondary).copyWith(height: 1.4)),
                      ),
                  ]),
                ),
              ),
              const SizedBox(height: 16),
              Text(b['source'] as String, style: mono(11, color: AppColors.labelMuted)),
            ],
          ]);
        },
      ),
    );
  }
}


/// Settings > YOUR AI KEYS: the user's own free provider keys (bring your own
/// key). Saved on this device only; see [ProviderKeys] for where they travel.
class ProviderKeysCard extends StatefulWidget {
  const ProviderKeysCard({super.key});

  @override
  State<ProviderKeysCard> createState() => _ProviderKeysCardState();
}

class _ProviderKeysCardState extends State<ProviderKeysCard> {
  final Map<String, TextEditingController> _c = {
    for (final id in ProviderKeys.fields.keys) id: TextEditingController(),
  };
  Map<String, String> _saved = {};

  @override
  void initState() {
    super.initState();
    ProviderKeys.all().then((m) {
      if (!mounted) return;
      setState(() {
        _saved = Map<String, String>.from(m);
        for (final e in m.entries) {
          _c[e.key]!.text = e.value;
        }
      });
    });
  }

  @override
  void dispose() {
    for (final c in _c.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _change(String id, String v) async {
    await ProviderKeys.set(id, v);
    if (!mounted) return;
    setState(() {
      if (v.trim().isEmpty) {
        _saved.remove(id);
      } else {
        _saved[id] = v.trim();
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    final n = _saved.keys.where((k) => k != 'cloudflare_account').length;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(s.keysExplain, style: const TextStyle(fontSize: 13, height: 1.4)),
        const SizedBox(height: 8),
        Text(n == 0 ? s.keysNone : s.keysCount(n),
            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: n == 0 ? AppColors.degraded : AppColors.ok)),
        for (final e in ProviderKeys.fields.entries) ...[
          const SizedBox(height: 12),
          TextField(
            key: Key('key_${e.key}'),
            controller: _c[e.key],
            obscureText: true,
            enableSuggestions: false,
            autocorrect: false,
            textDirection: TextDirection.ltr,
            onChanged: (v) => _change(e.key, v),
            decoration: InputDecoration(
              labelText: e.value[1],
              suffixText: _saved.containsKey(e.key) ? s.keysSaved : null,
              filled: true,
              fillColor: AppColors.surfaceRaised,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: AppColors.border)),
              enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: AppColors.border)),
            ),
          ),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton(
              key: Key('keylink_${e.key}'),
              onPressed: () => urlOpener(Uri.parse(e.value[2])),
              child: Text(s.keysGetFree, textDirection: s.isAr ? TextDirection.rtl : TextDirection.ltr),
            ),
          ),
        ],
      ]),
    );
  }
}
