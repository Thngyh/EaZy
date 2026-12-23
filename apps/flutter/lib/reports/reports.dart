import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../management/management.dart' show Data, failure;
import '../monitoring/provenance.dart';
import '../analysis/analysis.dart';

/// Reads the existing per-point aggregate and non-posting preview contracts.
class ReportsPage extends StatefulWidget {
  const ReportsPage({
    required this.api,
    required this.pointId,
    this.consumer = false,
    super.key,
  });
  final ApiClient api;
  final String pointId;
  final bool consumer;
  @override
  State<ReportsPage> createState() => _ReportsPageState();
}

class _ReportsPageState extends State<ReportsPage> {
  String period = 'week';
  DateTime month = DateTime.now().toUtc().add(const Duration(hours: 8));
  bool busy = false;
  String? error, cursor;
  Data? usage, preview, live;
  List<Data> rows = [], alerts = [];
  Set<String> unavailableSections = {};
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
      usage = preview = live = null;
      rows = [];
      alerts = [];
      cursor = null;
      unavailableSections = {};
    });
    try {
      final unavailable = <String>{};
      Future<Data?> readSection(
        String section,
        Future<Data> Function() read,
      ) async {
        try {
          return await read();
        } on ApiFailure catch (error) {
          if (!widget.api.environment.sparkLocal ||
              !{0, 429, 500, 502, 503, 504}.contains(error.status)) {
            rethrow;
          }
          unavailable.add(section);
          return null;
        }
      }

      final results = await Future.wait([
        readSection(
          'usage',
          () => widget.api.request(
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
        ),
        readSection(
          'cost',
          () => widget.api.request(
            'GET',
            '$base/billing/preview',
            query: {'period': monthKey},
          ),
        ),
        if (widget.api.environment.simulationEnabled)
          readSection(
            'alerts',
            () => widget.api.request(
              'GET',
              '$base/alerts',
              query: {'limit': '50'},
            ),
          ),
        if (widget.consumer)
          readSection('live', () => widget.api.request('GET', '$base/live')),
      ]);
      if (!mounted) return;
      if (results.every((result) => result == null)) {
        throw const ApiFailure(
          'Electricity Usage is temporarily unavailable. Try again.',
        );
      }
      if (more &&
          results[0] != null &&
          results[0]!['provenance'] != previousSource) {
        setState(() => busy = false);
        await load();
        return;
      }
      setState(() {
        usage = results[0];
        preview = results[1];
        unavailableSections = unavailable;
        rows = results[0] == null
            ? []
            : [
                ...previous,
                ...(results[0]!['items'] as List).map((r) {
                  final row = Data.from(r as Map);
                  // A counter baseline establishes no consumption delta.
                  return row['delta_count'] == 0
                      ? {...row, 'observed_kwh': null}
                      : row;
                }),
              ];
        cursor = results[0]?['next_cursor'] as String?;
        if (widget.consumer) live = results.last;
        alerts = !widget.api.environment.simulationEnabled
            ? []
            : (results[2]?['items'] as List? ?? [])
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
      title: Text(widget.consumer ? 'Electricity Usage' : 'Point usage report'),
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
              if (widget.consumer) ...[
                MetricTile(
                  'Current power',
                  live?['freshness'] == 'FRESH' &&
                          live?['quality'] == 'ACCEPTED' &&
                          live?['latest'] is Map
                      ? "${(live!['latest'] as Map)['power_w']} W"
                      : 'Unknown',
                  unavailableSections.contains('live')
                      ? 'Temporarily unavailable · Refresh report'
                      : statusLabel(live?['freshness']),
                  icon: Icons.bolt_outlined,
                ),
                const SizedBox(height: 20),
                if (widget.api.environment.analysisEnabled)
                  ListTile(
                    title: const Text('AI Insights'),
                    subtitle: const Text(
                      'Usage Forecast · Unusual Usage · Energy Insights',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => Navigator.of(context).push<void>(
                      PageRouteBuilder<void>(
                        pageBuilder: (_, _, _) => AnalysisPage(
                          api: widget.api,
                          pointId: widget.pointId,
                          consumer: true,
                        ),
                        transitionDuration: Duration.zero,
                      ),
                    ),
                  ),
                ExpansionTile(
                  title: const Text('Advanced Details'),
                  children: [
                    for (final entry in {
                      'Voltage': 'voltage_v',
                      'Current': 'current_a',
                      'Frequency': 'frequency_hz',
                      'Power factor': 'power_factor',
                      'Last updated': 'measured_at',
                    }.entries)
                      ListTile(
                        title: Text(entry.key),
                        trailing: Text(
                          entry.value == 'measured_at'
                              ? formatMyt(
                                  (live?['latest'] as Map?)?[entry.value],
                                )
                              : '${(live?['latest'] as Map?)?[entry.value] ?? 'Unknown'}',
                        ),
                      ),
                  ],
                ),
              ] else
                const PageHeading(
                  'Usage & cost evidence',
                  'Electricity from your property meter',
                ),
              Notice(
                widget.consumer
                    ? 'Recorded readings show only electricity that the meter has reported. Missing readings are marked Unknown.'
                    : 'Partial observed usage only. Missing intervals remain Unknown, not zero. Coverage is unverified; overlapping points are never added.',
              ),
              const SizedBox(height: 20),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'day', label: Text('Today')),
                  ButtonSegment(value: 'week', label: Text('Week')),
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
                label: Text('Cost preview month: ${formatMonth(monthKey)}'),
              ),
              const SizedBox(height: 20),
              SectionCard(
                title: widget.consumer
                    ? 'Electricity used over time'
                    : 'Accepted consumption trend',
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text('${formatMyt(start)} to ${formatMyt(end)}'),
                    if (usage != null)
                      Text(
                        telemetryOriginLabel({
                          ...?usage,
                          if (usage?['provenance'] == null)
                            'provenance': 'LOCAL_SIMULATOR',
                        }),
                      ),
                    if (!widget.consumer &&
                        usage?['provenance'] == 'PZEM_PILOT')
                      const Notice(
                        'Pilot usage is excluded from Stage 5A pricing. The cost preview below uses separate simulator evidence and does not price these pilot readings.',
                      ),
                    if (usage?['has_quarantined_epochs'] == true)
                      const Notice(
                        'Quarantined evidence exists; some consumption remains unknown.',
                      ),
                    if (unavailableSections.contains('usage'))
                      const Text(
                        'Usage history is temporarily unavailable. Refresh report to retry.',
                      )
                    else if (rows.isEmpty)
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
                          '${formatPeriodLabel(row['local_label'])} · ${widget.consumer ? displayQuantity(row['observed_kwh'], 'kWh') : '${row['observed_kwh'] ?? 'Unknown'} kWh'}',
                        ),
                        subtitle: Text(
                          widget.consumer
                              ? 'Partial recorded usage${row['has_gaps'] == true ? ' · reporting gaps' : ''}${row['has_unallocated'] == true ? ' · incomplete boundary data' : ''}'
                              : 'PARTIAL · revision ${row['revision']}${row['has_gaps'] == true ? ' · reporting gaps' : ''}${row['has_unallocated'] == true ? ' · boundary energy unallocated' : ''}',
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
              if (unavailableSections.contains('cost'))
                const SectionCard(
                  title: 'Monthly cost estimate',
                  child: Text(
                    'Cost estimate is temporarily unavailable. Refresh report to retry.',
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
                        widget.consumer
                            ? 'Recorded use: ${displayQuantity(preview!['observed_kwh'], 'kWh')}'
                            : 'Accepted observed energy: ${preview!['observed_kwh'] ?? 'Unknown'} kWh',
                      ),
                      if (!widget.consumer)
                        Text(
                          'Availability: ${preview!['calculation_availability']} · ${preview!['usage_completeness']}',
                        ),
                      if (!widget.consumer)
                        Text(
                          'Pricing revision: ${preview!['rate_version_id'] ?? 'Not effective'}',
                        ),
                      if (!widget.consumer)
                        Text(
                          'Aggregate revision: ${preview!['aggregate_revision'] ?? 'Unknown'}',
                        ),
                      Text(
                        widget.consumer
                            ? 'Viewing this estimate does not create charges. Eligible Prepaid Demo charges appear in Home Wallet. TNB monthly charges are finalized when the applicable tariff evidence is available.'
                            : 'Monthly preview is separate from Today / 7-day trends. No wallet deduction or financial obligation. TNB extra charges are assessed at month close.',
                      ),
                      if (!widget.consumer)
                        for (final warning
                            in preview!['warnings'] as List? ?? [])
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
                    if (unavailableSections.contains('alerts'))
                      const Text(
                        'Alert history is temporarily unavailable. Refresh report to retry.',
                      )
                    else if (alerts.isEmpty)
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
