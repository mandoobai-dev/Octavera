import 'package:flutter/material.dart';

import '../theme.dart';
import 'status_chip.dart';

/// One AI manager: tinted number badge, name, role, status chip, provider
/// box and last-run box (design spec component list).
class ManagerCard extends StatelessWidget {
  const ManagerCard({
    super.key,
    required this.number,
    required this.tint,
    required this.name,
    required this.role,
    required this.statusKey,
    required this.statusText,
    required this.providerLabel,
    required this.provider,
    required this.lastRunLabel,
    required this.lastRun,
  });
  final int number;
  final Color tint;
  final String name, role, statusKey, statusText, providerLabel, provider, lastRunLabel, lastRun;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        border: Border.all(color: AppColors.border),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              Container(
                width: 40,
                height: 40,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: tint.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: tint.withValues(alpha: 0.45)),
                ),
                child: Text('$number', style: mono(16, color: tint, weight: FontWeight.w700)),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500)),
                    const SizedBox(height: 2),
                    Text(role, style: const TextStyle(fontSize: 13, color: AppColors.textSecondary)),
                  ],
                ),
              ),
              StatusChip(statusKey: statusKey, label: statusText),
            ],
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(child: _InfoBox(label: providerLabel, value: provider)),
              const SizedBox(width: 10),
              Expanded(child: _InfoBox(label: lastRunLabel, value: lastRun)),
            ],
          ),
        ],
      ),
    );
  }
}

class _InfoBox extends StatelessWidget {
  const _InfoBox({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(color: AppColors.background.withValues(alpha: 0.35), borderRadius: BorderRadius.circular(10), border: Border.all(color: AppColors.border)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: mono(10, color: AppColors.decorativeMuted)),
          const SizedBox(height: 4),
          Text(value, style: mono(12), overflow: TextOverflow.ellipsis),
        ],
      ),
    );
  }
}
