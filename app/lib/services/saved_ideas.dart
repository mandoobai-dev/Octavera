import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Saved ideas: any generated idea the user taps Save on, kept on the device
/// with SharedPreferences so it survives restarts. This is the user's own
/// record; nothing here ever deletes sample data or backend builds.
class SavedIdeasStore {
  SavedIdeasStore({Future<SharedPreferences> Function()? prefs}) : _prefs = prefs ?? SharedPreferences.getInstance;

  final Future<SharedPreferences> Function() _prefs;
  static const storageKey = 'octavera.saved_ideas.v1';

  final ValueNotifier<List<Map<String, dynamic>>> ideas = ValueNotifier(const []);

  Future<void> load() async {
    final p = await _prefs();
    final raw = p.getString(storageKey);
    if (raw == null || raw.isEmpty) return;
    try {
      final list = [for (final e in (jsonDecode(raw) as List)) if (e is Map) e.cast<String, dynamic>()];
      ideas.value = list;
    } catch (_) {
      // A corrupt value must never crash startup; keep the empty list.
    }
  }

  /// Returns false when an idea with the same name is already saved.
  Future<bool> save(Map<String, dynamic> idea) async {
    final name = (idea['name'] as String? ?? '').trim();
    if (name.isEmpty) return false;
    final current = [...ideas.value];
    final dupe = current.any((e) => ((e['name'] as String? ?? '').trim().toLowerCase()) == name.toLowerCase());
    if (dupe) return false;
    current.insert(0, idea);
    ideas.value = current;
    final p = await _prefs();
    await p.setString(storageKey, jsonEncode(current));
    return true;
  }

  bool isSaved(String name) {
    final n = name.trim().toLowerCase();
    return ideas.value.any((e) => ((e['name'] as String? ?? '').trim().toLowerCase()) == n);
  }

  Future<void> remove(String name) async {
    final n = name.trim().toLowerCase();
    ideas.value = [
      for (final e in ideas.value)
        if (((e['name'] as String? ?? '').trim().toLowerCase()) != n) e,
    ];
    final p = await _prefs();
    await p.setString(storageKey, jsonEncode(ideas.value));
  }
}

/// App-wide instance. Non-final so tests can swap in a store with mock prefs.
SavedIdeasStore savedIdeas = SavedIdeasStore();
