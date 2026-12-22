import 'package:flutter/material.dart';

import 'theme.dart';
import 'presentation.dart';
export 'presentation.dart';

class Brand extends StatelessWidget {
  const Brand({this.compact = false, super.key});
  final bool compact;
  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      Image.asset(
        'assets/eazy_power_icon.png',
        width: 36,
        height: 36,
        semanticLabel: 'EaZy',
      ),
      if (!compact) ...[
        const SizedBox(width: 10),
        const Text(
          'EaZy',
          style: TextStyle(
            fontSize: 25,
            fontWeight: FontWeight.w700,
            letterSpacing: -1,
          ),
        ),
      ],
    ],
  );
}

class StatusPill extends StatelessWidget {
  const StatusPill(
    this.label, {
    this.icon = Icons.info_outline,
    this.warning = false,
    super.key,
  });
  final String label;
  final IconData icon;
  final bool warning;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
    decoration: BoxDecoration(
      color: warning ? EaZyColors.warningSoft : EaZyColors.surfaceMuted,
      borderRadius: BorderRadius.circular(8),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(
          icon,
          size: 16,
          color: warning ? EaZyColors.warning : EaZyColors.ink2,
        ),
        const SizedBox(width: 6),
        Flexible(
          child: Text(
            label,
            style: const TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w500,
              color: EaZyColors.ink2,
            ),
          ),
        ),
      ],
    ),
  );
}

class ProductBody extends StatelessWidget {
  const ProductBody({required this.children, super.key});
  final List<Widget> children;
  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) => SingleChildScrollView(
      padding: EdgeInsets.all(box.maxWidth < 600 ? 16 : 32),
      child: Align(
        alignment: Alignment.topCenter,
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1280),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: children,
          ),
        ),
      ),
    ),
  );
}

class PageHeading extends StatelessWidget {
  const PageHeading(
    this.title,
    this.subtitle, {
    this.actions = const [],
    super.key,
  });
  final String title, subtitle;
  final List<Widget> actions;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 24),
    child: LayoutBuilder(
      builder: (context, box) {
        final text = Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Semantics(
              header: true,
              child: Text(
                title,
                style: Theme.of(context).textTheme.headlineMedium,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              subtitle,
              style: const TextStyle(color: EaZyColors.ink2, height: 1.5),
            ),
          ],
        );
        return box.maxWidth < 720
            ? Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  text,
                  if (actions.isNotEmpty) ...[
                    const SizedBox(height: 16),
                    Wrap(spacing: 8, runSpacing: 8, children: actions),
                  ],
                ],
              )
            : Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(child: text),
                  const SizedBox(width: 16),
                  Wrap(spacing: 8, children: actions),
                ],
              );
      },
    ),
  );
}

class SectionCard extends StatelessWidget {
  const SectionCard({
    required this.title,
    this.subtitle,
    required this.child,
    this.icon,
    super.key,
  });
  final String title;
  final String? subtitle;
  final IconData? icon;
  final Widget child;
  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              if (icon != null) ...[
                Icon(icon, color: EaZyColors.ink2, size: 22),
                const SizedBox(width: 12),
              ],
              Expanded(
                child: Semantics(
                  header: true,
                  child: Text(
                    title,
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                ),
              ),
            ],
          ),
          if (subtitle != null) ...[
            const SizedBox(height: 8),
            Text(
              subtitle!,
              style: const TextStyle(color: EaZyColors.ink2, height: 1.5),
            ),
          ],
          const SizedBox(height: 20),
          child,
        ],
      ),
    ),
  );
}

class MetricTile extends StatelessWidget {
  const MetricTile(
    this.label,
    this.value,
    this.detail, {
    required this.icon,
    this.highlight = false,
    super.key,
  });
  final String label, value, detail;
  final IconData icon;
  final bool highlight;
  @override
  Widget build(BuildContext context) => ConstrainedBox(
    constraints: const BoxConstraints(minHeight: 184),
    child: Card(
      color: highlight ? EaZyColors.goldPale : null,
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    label,
                    style: const TextStyle(color: EaZyColors.ink2),
                  ),
                ),
                Icon(icon, size: 22, color: EaZyColors.ink2),
              ],
            ),
            const SizedBox(height: 20),
            Text(value, style: Theme.of(context).textTheme.headlineLarge),
            const SizedBox(height: 8),
            Text(
              detail,
              style: const TextStyle(color: EaZyColors.ink2, height: 1.4),
            ),
          ],
        ),
      ),
    ),
  );
}

class ResponsiveGrid extends StatelessWidget {
  const ResponsiveGrid({required this.children, this.minimum = 240, super.key});
  final List<Widget> children;
  final double minimum;
  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final columns = (box.maxWidth / (minimum + 16)).floor().clamp(1, 4);
      final width = (box.maxWidth - (columns - 1) * 16) / columns;
      return Wrap(
        spacing: 16,
        runSpacing: 16,
        children: children.asMap().entries.map((entry) {
          final remaining = children.length - (entry.key ~/ columns) * columns;
          final count = remaining < columns ? remaining : columns;
          final itemWidth = count == columns
              ? width
              : (box.maxWidth - (count - 1) * 16) / count;
          return SizedBox(width: itemWidth, child: entry.value);
        }).toList(),
      );
    },
  );
}

class Notice extends StatelessWidget {
  const Notice(this.message, {this.icon = Icons.info_outline, super.key});
  final String message;
  final IconData icon;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: EaZyColors.goldPale,
      borderRadius: BorderRadius.circular(12),
      border: Border.all(color: EaZyColors.goldSoft),
    ),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 20, color: EaZyColors.ink2),
        const SizedBox(width: 12),
        Expanded(
          child: Text(
            message,
            style: const TextStyle(color: EaZyColors.ink2, height: 1.5),
          ),
        ),
      ],
    ),
  );
}

Future<void> explainFeature(
  BuildContext context,
  String title,
  String reason,
) => showDialog<void>(
  useRootNavigator: false,
  context: context,
  builder: (context) => AlertDialog(
    title: Text(title),
    content: SingleChildScrollView(child: Text(reason)),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Close'),
      ),
    ],
  ),
);

/// Charts use only supplied observed rows. Missing periods are never zero-filled.
class ObservedUsageChart extends StatelessWidget {
  const ObservedUsageChart({required this.rows, super.key});
  final List<Map<String, Object?>> rows;
  @override
  Widget build(BuildContext context) {
    final values = rows
        .map((r) => double.tryParse('${r['observed_kwh']}'))
        .toList();
    final known = values
        .whereType<double>()
        .where((v) => v.isFinite && v >= 0)
        .toList();
    final maximum = known.fold<double>(0, (a, b) => a > b ? a : b);
    if (known.isEmpty) {
      return const Notice(
        'No observed usage is available. Missing periods are unknown, not zero.',
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'Observed kWh · partial periods',
          style: TextStyle(fontWeight: FontWeight.w500),
        ),
        const SizedBox(height: 16),
        ...List.generate(rows.length, (index) {
          final value = values[index];
          final valid = value != null && value.isFinite && value >= 0;
          return Semantics(
            label:
                '${formatPeriodLabel(rows[index]['local_label'])}: ${valid ? '${rows[index]['observed_kwh']} kWh, partial' : 'Unknown'}',
            child: ExcludeSemantics(
              child: Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${formatPeriodLabel(rows[index]['local_label'])} · ${valid ? '${rows[index]['observed_kwh']} kWh' : 'Unknown'}',
                    ),
                    const SizedBox(height: 6),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(4),
                      child: LinearProgressIndicator(
                        value: valid ? (maximum == 0 ? 0 : value / maximum) : 0,
                        minHeight: 8,
                        color: EaZyColors.goldDark,
                        backgroundColor: EaZyColors.surfaceMuted,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          );
        }),
        const Text(
          'Bars compare observed values only. The table below retains exact server values and data-quality flags.',
        ),
      ],
    );
  }
}

String formatSen(int sen) =>
    'RM${sen < 0 ? '-' : ''}${sen.abs() ~/ 100}.${(sen.abs() % 100).toString().padLeft(2, '0')}';

String displayQuantity(Object? raw, String unit, {int decimals = 2}) {
  final value = double.tryParse(raw?.toString() ?? '');
  if (value == null || !value.isFinite || value < 0) return 'Unknown';
  final precision = decimals == 0
      ? 1.0
      : decimals == 1
      ? 0.1
      : 0.01;
  if (value > 0 && value < precision) {
    return '<${precision.toStringAsFixed(decimals)} $unit';
  }
  final formatted = value.toStringAsFixed(decimals);
  final compact = formatted.contains('.')
      ? formatted.replaceFirst(RegExp(r'\.?0+$'), '')
      : formatted;
  return '$compact $unit';
}
