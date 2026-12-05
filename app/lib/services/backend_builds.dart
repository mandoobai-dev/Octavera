import 'dart:async';
import 'dart:convert';
import 'dart:io';

import '../config.dart';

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

  Future<Map<String, dynamic>> latest() => _call('GET', _u('/api/v1/builds/latest'));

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
