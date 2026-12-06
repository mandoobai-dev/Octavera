import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:url_launcher/url_launcher.dart';

import '../config.dart';

/// Tests switch this off so screens do not wait on a network that cannot
/// answer under the test clock.
bool backendScreensLive = true;

/// Opens a URL in the phone's browser (used for APK downloads). Tests replace it.
Future<bool> Function(Uri url) urlOpener = (Uri url) => launchUrl(url, mode: LaunchMode.externalApplication);

/// App-wide signal that build state changed, so the Builds screen (which an
/// IndexedStack keeps alive in the background) resets its stale live card and
/// refetches instead of showing the previous run as if it were the new one.
class BuildsEvents {
  BuildsEvents._();

  static final ValueNotifier<int> version = ValueNotifier<int>(0);

  /// True only for the listener run right after [buildStarted]: the live card
  /// shows a local "starting" placeholder until the backend answers.
  static bool startedNew = false;

  static void buildStarted(String ideaName) {
    startedNew = true;
    lastIdeaName = ideaName;
    version.value++;
  }

  /// Plain refetch (tab opened again, app resumed): keep the current card.
  static void refreshRequested() => version.value++;

  static String lastIdeaName = '';
}

/// Set to a tab index to ask the home shell to switch tabs (after a build
/// starts, so the user lands on the live build card). The shell consumes it.
final tabRequest = ValueNotifier<int?>(null);

/// Thin client for the backend's real Start build endpoints (M8).
///
/// The backend dispatches build-generated.yml on GitHub Actions with a
/// fine-grained token that lives only in the host's env; the app never sees
/// a token. [fetcher] is injectable so widget tests never touch the network.
class BackendBuilds {
  BackendBuilds({this.baseUrl = kBackendBaseUrl, this.fetcher});

  final String baseUrl;

  /// (method, url, body) -> decoded JSON object. Throws on non-2xx.
  final Future<Map<String, dynamic>> Function(String method, Uri url, Map<String, dynamic>? body)? fetcher;

  Uri _u(String path) => Uri.parse('${baseUrl.replaceAll(RegExp(r'/+$'), '')}$path');

  Future<Map<String, dynamic>> _call(String method, Uri url, [Map<String, dynamic>? body]) async {
    if (fetcher != null) return fetcher!(method, url, body);
    final c = HttpClient()..connectionTimeout = const Duration(seconds: 10);
    try {
      final req = method == 'POST' ? await c.postUrl(url) : await c.getUrl(url);
      final key = await ApiKeyStore.get();
      if (key.isNotEmpty) req.headers.set(ApiKeyStore.headerName, key);
      await ProviderKeys.apply(req);
      if (body != null) {
        req.headers.contentType = ContentType.json;
        req.write(jsonEncode(body));
      }
      final res = await req.close().timeout(const Duration(minutes: 5));
      final text = await res.transform(utf8.decoder).join();
      if (res.statusCode < 200 || res.statusCode >= 300) {
        throw BuildException(res.statusCode, _detail(text));
      }
      return jsonDecode(text) as Map<String, dynamic>;
    } finally {
      c.close();
    }
  }

  static String _detail(String text) {
    try {
      final d = jsonDecode(text);
      if (d is Map && d['detail'] != null) {
        final det = d['detail'];
        return det is String ? det : jsonEncode(det);
      }
    } catch (_) {}
    return text;
  }

  /// Start a build for [idea] (a full idea map from a live Generate run).
  Future<Map<String, dynamic>> start(Map<String, dynamic> idea) =>
      _call('POST', _u('/api/v1/builds'), {'idea': idea});

  /// Start a build for an idea file that already lives in the repo's scripts/
  /// folder (for example idea_focussprints.json). The backend validates the name.
  Future<Map<String, dynamic>> startFromFile(String ideaFile) =>
      _call('POST', _u('/api/v1/builds'), {'idea_file': ideaFile});

  Future<Map<String, dynamic>> status(String buildId) => _call('GET', _u('/api/v1/builds/$buildId'));

  /// Every build the backend has stored, newest first: {builds: [...]}.
  Future<Map<String, dynamic>> list() => _call('GET', _u('/api/v1/builds'));

  Future<Map<String, dynamic>> latest() => _call('GET', _u('/api/v1/builds/latest'));

  /// The most recent real manager run (404 when none has happened yet).
  /// Real counts for the dashboard (ideas, approved, rejected, builds).
  Future<Map<String, dynamic>> stats() => _call('GET', _u('/api/v1/stats'));

  /// Saved evaluated ideas, best first.
  /// Real public-source research for a keyword: {findings, errors}.
  Future<Map<String, dynamic>> research(String q) =>
      _call('GET', _u('/api/v1/research?q=${Uri.encodeQueryComponent(q)}'));

  Future<Map<String, dynamic>> ideas() => _call('GET', _u('/api/v1/ideas'));

  /// Providers, active models and the privacy line per provider.
  Future<Map<String, dynamic>> providersRegistry() => _call('GET', _u('/api/v1/providers/registry'));

  Future<Map<String, dynamic>> latestRun() => _call('GET', _u('/api/v1/runs/latest'));

  /// Direct APK download URL (streams through the backend). The app hands
  /// this to the user to open in a browser, which installs the APK.
  Uri apkUrl(String buildId) => _u('/api/v1/builds/$buildId/apk');
}

class BuildException implements Exception {
  BuildException(this.statusCode, this.detail);
  final int statusCode;
  final String detail;

  bool get notConfigured => statusCode == 503;
  bool get busy => statusCode == 409;
  bool get notFound => statusCode == 404;

  @override
  String toString() => detail;
}

/// Access key for the backend. The backend only asks for it once its host sets
/// OCTAVERA_API_KEY; until then nothing is sent or shown. The user pastes the
/// key once and it stays on this device (SharedPreferences). It is never part
/// of the app file or the repo.
class ApiKeyStore {
  static const headerName = 'X-Octavera-Key';
  static const storageKey = 'octavera.api_key.v1';
  static String? _cached;

  /// The saved key, or an empty string when none is saved.
  static Future<String> get() async {
    final cached = _cached;
    if (cached != null) return cached;
    try {
      final p = await SharedPreferences.getInstance();
      return _cached = (p.getString(storageKey) ?? '').trim();
    } catch (_) {
      return '';
    }
  }

  static Future<void> set(String value) async {
    final v = value.trim();
    _cached = v;
    try {
      final p = await SharedPreferences.getInstance();
      await p.setString(storageKey, v);
    } catch (_) {
      // Keep the in-memory value for this session if storage fails.
    }
  }
}


/// The user's own free provider keys (bring your own key). They are stored only
/// on this device (SharedPreferences, app-private storage, not encrypted) and
/// sent as request headers over HTTPS with each AI call. The server uses them
/// for that one request only and does not store or log them.
class ProviderKeys {
  /// field id -> (request header, label, free key page)
  static const fields = <String, List<String>>{
    'gemini': ['X-Gemini-Key', 'Gemini', 'https://aistudio.google.com/apikey'],
    'groq': ['X-Groq-Key', 'Groq', 'https://console.groq.com/keys'],
    'cloudflare': ['X-Cloudflare-Token', 'Cloudflare Workers AI token', 'https://dash.cloudflare.com/profile/api-tokens'],
    'cloudflare_account': ['X-Cloudflare-Account', 'Cloudflare account ID', 'https://dash.cloudflare.com/'],
    'openrouter': ['X-OpenRouter-Key', 'OpenRouter', 'https://openrouter.ai/keys'],
    'nvidia': ['X-Nvidia-Key', 'NVIDIA (optional)', 'https://build.nvidia.com/settings/api-keys'],
  };
  static const _prefix = 'octavera.provider_key.v1.';
  static Map<String, String>? _cache;

  static Future<Map<String, String>> all() async {
    final c = _cache;
    if (c != null) return c;
    final out = <String, String>{};
    try {
      final p = await SharedPreferences.getInstance();
      for (final id in fields.keys) {
        final v = (p.getString('$_prefix$id') ?? '').trim();
        if (v.isNotEmpty) out[id] = v;
      }
    } catch (_) {}
    return _cache = out;
  }

  static Future<void> set(String id, String value) async {
    final v = value.trim();
    final m = Map<String, String>.from(await all());
    if (v.isEmpty) {
      m.remove(id);
    } else {
      m[id] = v;
    }
    _cache = m;
    try {
      final p = await SharedPreferences.getInstance();
      if (v.isEmpty) {
        await p.remove('$_prefix$id');
      } else {
        await p.setString('$_prefix$id', v);
      }
    } catch (_) {}
  }

  /// Header name -> value for every saved key.
  static Future<Map<String, String>> headers() async {
    final m = await all();
    return {for (final e in m.entries) fields[e.key]![0]: e.value};
  }

  static Future<void> apply(HttpClientRequest req) async {
    for (final e in (await headers()).entries) {
      req.headers.set(e.key, e.value);
    }
  }

  /// Tests only: forget the in-memory copy.
  @visibleForTesting
  static void resetCacheForTest() => _cache = null;

  static Future<bool> hasAny() async => (await all()).isNotEmpty;
}
