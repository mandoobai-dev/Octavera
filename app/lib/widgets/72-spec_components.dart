import 'package:flutter/material.dart';

import '../theme.dart';
import 'status_chip.dart';

BoxDecoration _card({Color? color}) => BoxDecoration(
      color: color ?? AppColors.surface,
      border: Border.all(color: AppColors.border),
      borderRadius: BorderRadius.circular(16),
    );

/// Page header: title 34 light, subtitle, SAMPLE DATA chip, over the copper and
/// violet glow background (static gradients, no blur layers).
class GlowBackground extends StatelessWidget {
  const GlowBackground({super.key, required this.child});
  final Widget child;
  @override
  Widget build(BuildContext context) => DecoratedBox(
        decoration: const BoxDecoration(
          gradient: RadialGradient(
            center: AlignmentDirectional(1.0, -1.0),
            radius: 1.1,
            colors: [Color(0x33D98A5B), Color(0x00D98A5B)],
          ),
        ),
        child: DecoratedBox(
          decoration: const BoxDecoration(
            gradient: RadialGradient(
              center: AlignmentDirectional(-1.0, 1.0),
              radius: 1.0,
              colors: [Color(0x1F7B5CF0), Color(0x007B5CF0)],
            ),
          ),
          child: child,
        ),
      );
}

class PageHeader extends StatelessWidget {
  const PageHeader({super.key, required this.title, required this.subtitle, this.chip, this.eyebrow});
  final String? eyebrow;
  final String title;
  final String subtitle;
  final String? chip;
  @override
  Widget build(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (eyebrow != null) ...[
            Text(eyebrow!, style: const TextStyle(fontSize: 15, color: AppColors.textSecondary)),
            const SizedBox(height: 4),
          ],
          Text(title, style: Theme.of(context).textTheme.headlineLarge?.copyWith(fontWeight: FontWeight.w300, fontSize: 34)),
          const SizedBox(height: 8),
          Text(subtitle, style: const TextStyle(fontSize: 15, color: AppColors.textSecondary)),
          if (chip != null) ...[
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: BoxDecoration(border: Border.all(color: AppColors.border), borderRadius: BorderRadius.circular(20)),
              child: Text(chip!, style: mono(11, color: AppColors.textSecondary).copyWith(letterSpacing: 1.0)),
            ),
          ],
        ],
      );
}

enum BuildStepState { done, active, pending, failed }

/// Vertical stepper: dot, label, state text. Progress direction follows text direction.
class BuildStepper extends StatelessWidget {
  const BuildStepper({super.key, required this.steps});
  final List<(String label, BuildStepState state, String stateText)> steps;
  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: _card(),
      child: Column(
        children: [
          for (var i = 0; i < steps.length; i++)
            IntrinsicHeight(
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  SizedBox(
                    width: 24,
                    child: Column(children: [
                      _dot(steps[i].$2),
                      if (i < steps.length - 1)
                        Expanded(child: Container(width: 1.5, color: steps[i].$2 == BuildStepState.done ? AppColors.ok.withValues(alpha: 0.6) : AppColors.border)),
                    ]),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.only(bottom: 14),
                      child: Row(children: [
                        Expanded(child: Text(steps[i].$1, style: TextStyle(fontSize: 15, color: steps[i].$2 == BuildStepState.pending ? AppColors.textSecondary : AppColors.text))),
                        Text(steps[i].$3, style: mono(11, color: _color(steps[i].$2))),
                      ]),
                    ),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }

  static Color _color(BuildStepState s) => switch (s) {
        BuildStepState.done => AppColors.ok,
        BuildStepState.active => AppColors.copper,
        BuildStepState.failed => AppColors.failed,
        BuildStepState.pending => AppColors.decorativeMuted,
      };

  Widget _dot(BuildStepState s) {
    final c = _color(s);
    return Container(
      width: 20,
      height: 20,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: s == BuildStepState.pending ? Colors.transparent : c.withValues(alpha: 0.18),
        border: Border.all(color: c, width: 1.5),
      ),
      child: s == BuildStepState.done
          ? Icon(Icons.check, size: 12, color: c)
          : s == BuildStepState.active
              ? Center(child: Container(width: 8, height: 8, decoration: BoxDecoration(color: c, shape: BoxShape.circle)))
              : null,
    );
  }
}

/// Progress bar with copper gradient fill; fills from the start edge (mirrors in RTL).
class GradientBar extends StatelessWidget {
  const GradientBar({super.key, required this.fraction, this.color});
  final double fraction;
  final Color? color;
  @override
  Widget build(BuildContext context) => Container(
        height: 8,
        decoration: BoxDecoration(color: AppColors.surfaceRaised, borderRadius: BorderRadius.circular(4)),
        child: FractionallySizedBox(
          alignment: AlignmentDirectional.centerStart,
          widthFactor: fraction.clamp(0.0, 1.0),
          child: Container(
            decoration: BoxDecoration(
              gradient: color == null ? AppColors.criterionGradient : LinearGradient(colors: [color!, color!]),
              borderRadius: BorderRadius.circular(4),
            ),
          ),
        ),
      );
}

class QuotaBar extends StatelessWidget {
  const QuotaBar({super.key, required this.name, required this.usedText, required this.fraction, required this.statusKey, required this.statusText});
  final String name;
  final String usedText;
  final double fraction;
  final String statusKey;
  final String statusText;
  @override
  Widget build(BuildContext context) {
    final warn = fraction > 0.8;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: _card(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [
            Expanded(child: Text(name, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600))),
            StatusChip(statusKey: statusKey, label: statusText),
          ]),
          const SizedBox(height: 10),
          GradientBar(fraction: fraction, color: warn ? AppColors.degraded : null),
          const SizedBox(height: 8),
          Text(usedText, style: mono(11, color: AppColors.labelMuted)),
        ],
      ),
    );
  }
}

class ArtifactRow extends StatelessWidget {
  const ArtifactRow({super.key, required this.icon, required this.name, required this.meta, required this.sha, required this.signText});
  final IconData icon;
  final String name;
  final String meta;
  final String sha;
  final String signText;
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(16),
        decoration: _card(),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(color: AppColors.copper.withValues(alpha: 0.14), borderRadius: BorderRadius.circular(12), border: Border.all(color: AppColors.copper.withValues(alpha: 0.4))),
              child: Icon(icon, color: AppColors.copper),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(name, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
                const SizedBox(height: 4),
                Text(meta, style: mono(11, color: AppColors.textSecondary)),
                const SizedBox(height: 4),
                Text(sha, style: mono(10, color: AppColors.labelMuted), maxLines: 1, overflow: TextOverflow.ellipsis),
                const SizedBox(height: 6),
                Text(signText, style: const TextStyle(fontSize: 12, color: AppColors.degraded)),
              ]),
            ),
            const Padding(padding: EdgeInsets.only(top: 10), child: Icon(Icons.download_outlined, color: AppColors.textSecondary)),
          ],
        ),
      );
}

class SourceRow extends StatelessWidget {
  const SourceRow({super.key, required this.name, required this.detail, required this.enabled, required this.onChanged, this.chipText});
  final String name;
  final String detail;
  final bool enabled;
  final ValueChanged<bool> onChanged;
  final String? chipText;
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsetsDirectional.fromSTEB(16, 12, 8, 12),
        decoration: _card(),
        child: Row(children: [
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(name, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
              const SizedBox(height: 4),
              Text(detail, style: mono(11, color: AppColors.labelMuted)),
              if (chipText != null) ...[const SizedBox(height: 8), StatusChip(statusKey: 'degraded', label: chipText!)],
            ]),
          ),
          Switch(
            value: enabled,
            onChanged: onChanged,
            activeThumbColor: AppColors.copper,
            activeTrackColor: AppColors.copper.withValues(alpha: 0.35),
            inactiveThumbColor: AppColors.labelMuted,
            inactiveTrackColor: AppColors.surfaceRaised,
            trackOutlineColor: WidgetStateProperty.resolveWith((st) => st.contains(WidgetState.selected) ? Colors.transparent : AppColors.border),
          ),
        ]),
      );
}

class ProjectCard extends StatelessWidget {
  const ProjectCard({super.key, required this.name, required this.category, required this.versionLabel, required this.version, required this.statusKey, required this.statusText});
  final String name;
  final String category;
  final String versionLabel;
  final String version;
  final String statusKey;
  final String statusText;
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(16),
        decoration: _card(),
        child: Row(children: [
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(name, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
              const SizedBox(height: 4),
              Text(category, style: const TextStyle(fontSize: 13, color: AppColors.textSecondary)),
              const SizedBox(height: 8),
              Text('$versionLabel $version', style: mono(11, color: AppColors.labelMuted)),
            ]),
          ),
          StatusChip(statusKey: statusKey, label: statusText),
          const SizedBox(width: 4),
          const Icon(Icons.chevron_right, color: AppColors.textSecondary),
        ]),
      );
}

/// Selectable pill chip (filters).
class PillChip extends StatelessWidget {
  const PillChip({super.key, required this.label, required this.selected});
  final String label;
  final bool selected;
  @override
  Widget build(BuildContext context) => Container(
        constraints: const BoxConstraints(minHeight: 48),
        padding: const EdgeInsets.symmetric(horizontal: 18),
        decoration: BoxDecoration(
          color: selected ? AppColors.copper.withValues(alpha: 0.16) : AppColors.surface,
          border: Border.all(color: selected ? AppColors.copper : AppColors.border),
          borderRadius: BorderRadius.circular(24),
        ),
        child: Center(widthFactor: 1, child: Text(label, style: TextStyle(fontSize: 14, color: selected ? AppColors.copper : AppColors.textSecondary, fontWeight: FontWeight.w600))),
      );
}

class SegmentTabs extends StatelessWidget {
  const SegmentTabs({super.key, required this.labels, required this.index});
  final List<String> labels;
  final int index;
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(4),
        decoration: _card(),
        child: Row(children: [
          for (var i = 0; i < labels.length; i++)
            Expanded(
              child: Container(
                height: 48,
                alignment: Alignment.center,
                decoration: BoxDecoration(color: i == index ? AppColors.surfaceRaised : Colors.transparent, borderRadius: BorderRadius.circular(12), border: i == index ? Border.all(color: AppColors.border) : null),
                child: Text(labels[i], style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: i == index ? AppColors.copper : AppColors.textSecondary)),
              ),
            ),
        ]),
      );
}

/// Big primary action card: title and subtitle on the copper gradient.
class GenerateCard extends StatelessWidget {
  const GenerateCard({super.key, required this.title, required this.subtitle, required this.onTap});
  final String title;
  final String subtitle;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) => Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(24),
          child: Ink(
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 22),
            decoration: BoxDecoration(gradient: AppColors.buttonGradient, borderRadius: BorderRadius.circular(24)),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w600, color: AppColors.onGradient)),
                const SizedBox(height: 4),
                Text(subtitle, style: const TextStyle(fontSize: 14, color: AppColors.onGradient)),
              ],
            ),
          ),
        ),
      );
}

/// Bottom navigation: rounded-square outline icon, copper filled when active.
class AppNavBar extends StatelessWidget {
  const AppNavBar({super.key, required this.index, required this.labels, required this.icons, required this.onTap});
  final int index;
  final List<String> labels;
  final List<IconData> icons;
  final ValueChanged<int> onTap;
  @override
  Widget build(BuildContext context) => Container(
        decoration: const BoxDecoration(color: AppColors.surface, border: Border(top: BorderSide(color: AppColors.border))),
        child: SafeArea(
          top: false,
          child: Row(
            children: [
              for (var i = 0; i < labels.length; i++)
                Expanded(
                  child: InkWell(
                    onTap: () => onTap(i),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 10),
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                        Container(
                          width: 40,
                          height: 36,
                          decoration: BoxDecoration(
                            color: i == index ? AppColors.copper.withValues(alpha: 0.2) : Colors.transparent,
                            borderRadius: BorderRadius.circular(12),
                            border: Border.all(color: i == index ? AppColors.copper : AppColors.labelMuted, width: 1.5),
                          ),
                          child: Icon(icons[i], size: 20, color: i == index ? AppColors.copper : AppColors.textSecondary),
                        ),
                        const SizedBox(height: 4),
                        Text(labels[i], style: TextStyle(fontSize: 12, color: i == index ? AppColors.copper : AppColors.textSecondary), maxLines: 1, overflow: TextOverflow.ellipsis),
                      ]),
                    ),
                  ),
                ),
            ],
          ),
        ),
      );
}
