import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../management/management.dart' show Data, failure;
import '../monitoring/provenance.dart';

/// Reads the existing per-point aggregate and non-posting preview contracts.
class ReportsPage extends StatefulWidget {
  const ReportsPage({required this.api, required this.pointId, super.key});
  final ApiClient api;
  final String pointId;
  @override
  State<ReportsPage> createState() => _ReportsPageState();
}

class _ReportsPageState extends State<ReportsPage> {
  String period = 'week';
  DateTime month = DateTime.now().toUtc().add(const Duration(hours: 8));
  bool busy = false;
  String? error, cursor;
  Data? usage, preview;
  List<Data> rows = [], alerts = [];
  late DateTime start, end;

  String get monthKey =>
      '${month.year}-${month.month.toString().padLeft(2, '0')}';
  String get base => 'monitoring-points/${widget.pointId}';

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load({bool more = false}) async {
    if (busy) return;
    final previous = more ? List<Data>.of(rows) : <Data>[];
    final previousSource = usage?['provenance'];
    final next = more ? cursor : null;
    if (!more) {
      final now = DateTime.now().toUtc().add(const Duration(hours: 8));
      final today = DateTime.utc(now.year, now.month, now.day);
      start =
          (period == 'month'
                  ? DateTime.utc(month.year, month.month)
                  : period == 'week'
                  ? today.subtract(const Duration(days: 6))
                  : today)
              .subtract(const Duration(hours: 8));
      end = period == 'month'
          ? DateTime.utc(
              month.year,
              month.month + 1,
            ).subtract(const Duration(hours: 8))
          : DateTime.now().toUtc().add(const Duration(seconds: 1));
    }
    setState(() {
      busy = true;
      error = null;
      usage = preview = null;
      rows = [];
      alerts = [];
      cursor = null;
    });
    try {
      final results = await Future.wait([
        widget.api.request(
          'GET',
          '$base/usage',
          query: {
            'interval': period == 'day' ? 'hour' : 'day',
            'start': start.toIso8601String(),
            'end': end.toIso8601String(),
            'limit': '50',
            'cursor': ?next,
          },
        ),
        widget.api.request(
          'GET',
          '$base/billing/preview',
          query: {'period': monthKey},
        ),
        if (!widget.api.environment.isStaging)
          widget.api.request('GET', '$base/alerts', query: {'limit': '50'}),
      ]);
      if (!mounted) return;
      if (more && results[0]['provenance'] != previousSource) {
        setState(() => busy = false);
        await load();
        return;
      }
      setState(() {
        usage = results[0];
        preview = results[1];
        rows = [
          ...previous,
          ...(results[0]['items'] as List).map((r) {
            final row = Data.from(r as Map);
            // A counter baseline establishes no consumption delta.
            return row['delta_count'] == 0
                ? {...row, 'observed_kwh': null}
                : row;
          }),
        ];
        cursor = results[0]['next_cursor'] as String?;
        alerts = results.length < 3
            ? []
            : (results[2]['items'] as List)
                  .map((r) => Data.from(r as Map))
                  .toList();
        alerts.sort((a, b) => '${b['event_at']}'.compareTo('${a['event_at']}'));
      });
    } on Exception catch (e) {
      if (mounted) setState(() => error = failure(e));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> chooseMonth() async {
    final selected = await showDatePicker(
      context: context,
      useRootNavigator: false,
      initialDate: DateTime(month.year, month.month),
      firstDate: DateTime(2020),
      lastDate: DateTime(2099, 12, 31),
    );
    if (selected == null || !mounted) return;
    setState(() => month = selected);
    await load();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Point usage report'),
      actions: [
        IconButton(
          onPressed: busy ? null : load,
          tooltip: 'Refresh report',
          icon: const Icon(Icons.refresh),
        ),
      ],
    ),
    body: busy
        ? const LoadingView()
        : error != null
        ? ErrorView(message: error!, onRetry: load)
        : ListView(
            padding: const EdgeInsets.all(20),
            children: [
              const PageHeading(
                'Usage & cost evidence',
                'One authorized point',
              ),
              const Notice(
                'Partial observed usage only. Missing intervals remain Unknown, not zero. Coverage is unverified; overlapping points are never added.',
              ),
              const SizedBox(height: 20),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'day', label: Text('Today')),
                  ButtonSegment(value: 'week', label: Text('7 days')),
                  ButtonSegment(value: 'month', label: Text('Month')),
                ],
                selected: {period},
                onSelectionChanged: (v) {
                  setState(() => period = v.single);
                  load();
                },
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: chooseMonth,
                icon: const Icon(Icons.calendar_month_outlined),
                label: Text('Cost preview month: $monthKey'),
              ),
              const SizedBox(height: 20),
              SectionCard(
                title: 'Accepted consumption trend',
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text('${formatMyt(start)} to ${formatMyt(end)}'),
                    Text(
                      telemetryOriginLabel({
                        ...?usage,
                        if (usage?['provenance'] == null)
                          'provenance': 'LOCAL_SIMULATOR',
                      }),
                    ),
                    if (usage?['provenance'] == 'PZEM_PILOT')
                      const Notice(
                        'Pilot usage is excluded from Stage 5A pricing. The cost preview below uses separate simulator evidence and does not price these pilot readings.',
                      ),
                    if (usage?['has_quarantined_epochs'] == true)
                      const Notice(
                        'Quarantined evidence exists; some consumption remains unknown.',
                      ),
                    if (rows.isEmpty)
                      const Padding(
                        padding: EdgeInsets.all(16),
                        child: Text(
                          'No accepted aggregates in this window. Consumption Unknown.',
                        ),
                      ),
                    if (rows.isNotEmpty) ObservedUsageChart(rows: rows),
                    for (final row in rows)
                      ListTile(
                        contentPadding: EdgeInsets.zero,
                        title: Text(
                          '${formatPeriodLabel(row['local_label'])} · ${row['observed_kwh'] ?? 'Unknown'} kWh',
                        ),
                        subtitle: Text(
                          'PARTIAL · revision ${row['revision']}${row['has_gaps'] == true ? ' · reporting gaps' : ''}${row['has_unallocated'] == true ? ' · boundary energy unallocated' : ''}',
                        ),
                      ),
                    if (cursor != null)
                      OutlinedButton(
                        onPressed: () => load(more: true),
                        child: const Text('More report intervals'),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 20),
              if (preview != null)
                SectionCard(
                  title:
                      'Monthly estimated cost · ${formatMonth(preview!['period_key'])}',
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        preview!['rounded_preview_sen'] == null
                            ? 'Estimated MYR cost unavailable'
                            : 'Estimated observed subtotal: ${formatSen(preview!['rounded_preview_sen'] as int)}',
                      ),
                      Text(
                        'Accepted observed energy: ${preview!['observed_kwh'] ?? 'Unknown'} kWh',
                      ),
                      Text(
                        'Availability: ${preview!['calculation_availability']} · ${preview!['usage_completeness']}',
                      ),
                      Text(
                        'Pricing revision: ${preview!['rate_version_id'] ?? 'Not effective'}',
                      ),
                      Text(
                        'Aggregate revision: ${preview!['aggregate_revision'] ?? 'Unknown'}',
                      ),
                      const Text(
                        'Monthly preview is separate from Today / 7-day trends. No wallet deduction or financial obligation. TNB calculations remain unverified.',
                      ),
                      for (final warning in preview!['warnings'] as List? ?? [])
                        Text('$warning'),
                    ],
                  ),
                ),
              const SizedBox(height: 20),
              SectionCard(
                title: 'Rule detections',
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Historical events, not a claim of a currently active fault. First history page only; open Alert history for pagination.',
                    ),
                    if (alerts.isEmpty)
                      const Text(
                        'No detections loaded. This does not prove normal electrical operation.',
                      ),
                    for (final event in alerts)
                      ListTile(
                        contentPadding: EdgeInsets.zero,
                        title: Text(
                          '${event['rule']} · ${event['observed_value']} ${event['unit']}',
                        ),
                        subtitle: Text(
                          '${formatMyt(event['event_at'])} · ${event['category']} · ${event['status']}\n${telemetryOriginLabel(event)}',
                        ),
                      ),
                  ],
                ),
              ),
            ],
          ),
  );
}
