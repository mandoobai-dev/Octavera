import 'package:flutter/material.dart';

import '../l10n.dart';
import '../services/backend_builds.dart';
import '../services/saved_ideas.dart';
import '../theme.dart';
import '../widgets/gradient_button.dart';
import '../widgets/spec_components.dart';

/// Saved ideas screen: every idea the user saved from Generate, newest first.
/// Each card carries a real Build button (same backend call as the Generate
/// screen) and a delete that only removes the saved entry, nothing else.
class SavedIdeasScreen extends StatefulWidget {
  const SavedIdeasScreen({super.key, this.builds});

  /// Injectable for tests; defaults to the hosted backend.
  final BackendBuilds? builds;

  @override
  State<SavedIdeasScreen> createState() => _SavedIdeasScreenState();
}

class _SavedIdeasScreenState extends State<SavedIdeasScreen> {
  String? _busyName;

  Future<void> _build(S s, Map<String, dynamic> idea) async {
    final name = (idea['name'] as String? ?? '').trim();
    if (name.isEmpty || _busyName != null) return;
    setState(() => _busyName = name);
    final builds = widget.builds ?? BackendBuilds();
    try {
      await builds.start(idea);
      BuildsEvents.buildStarted(name);
      // Item: land the user on the live build card right away.
      tabRequest.value = 3;
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.buildStartQueued)));
        Navigator.of(context).maybePop();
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
      if (mounted) setState(() => _busyName = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = S.of(context);
    return Scaffold(
      extendBodyBehindAppBar: true,
      appBar: AppBar(backgroundColor: Colors.transparent, scrolledUnderElevation: 0, toolbarHeight: 44),
      body: GlowBackground(
        child: SafeArea(
          child: ValueListenableBuilder<List<Map<String, dynamic>>>(
            valueListenable: savedIdeas.ideas,
            builder: (context, ideas, _) {
              if (ideas.isEmpty) {
                return Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(mainAxisSize: MainAxisSize.min, children: [
                      const Icon(Icons.bookmark_border, size: 40, color: AppColors.decorativeMuted),
                      const SizedBox(height: 12),
                      Text(s.savedIdeasEmpty,
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: AppColors.textSecondary, height: 1.5)),
                    ]),
                  ),
                );
              }
              return ListView(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                children: [
                  Text(s.savedIdeasTitle, style: mono(12, color: AppColors.copper).copyWith(letterSpacing: s.isAr ? 0 : 0.4)),
                  const SizedBox(height: 12),
                  for (final idea in ideas) ...[
                    _card(s, idea),
                    const SizedBox(height: 12),
                  ],
                ],
              );
            },
          ),
        ),
      ),
    );
  }

  Widget _card(S s, Map<String, dynamic> idea) {
    final name = (idea['name'] as String? ?? '').trim();
    final desc = idea['description'] as String? ?? '';
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(name, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600))),
          IconButton(
            key: Key('saved-delete-$name'),
            visualDensity: VisualDensity.compact,
            tooltip: s.savedIdeaDelete,
            icon: const Icon(Icons.delete_outline, size: 20, color: AppColors.labelMuted),
            onPressed: () => savedIdeas.remove(name),
          ),
        ]),
        if (desc.isNotEmpty) ...[
          const SizedBox(height: 4),
          Text(desc, style: const TextStyle(color: AppColors.textSecondary, height: 1.4)),
        ],
        const SizedBox(height: 12),
        GradientButton(
          key: Key('saved-build-$name'),
          onPressed: _busyName != null ? () {} : () => _build(s, idea),
          icon: _busyName == name ? Icons.hourglass_top : Icons.build,
          label: s.builderStart,
        ),
      ]),
    );
  }
}
