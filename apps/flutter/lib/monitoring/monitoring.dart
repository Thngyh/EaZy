import 'dart:async';

import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/states.dart';
import '../design/components.dart';

// Per-point backend reads only. No Firebase database subscriptions or local cache.
class MonitoringPage extends StatefulWidget {
  const MonitoringPage({required this.api, required this.pointId, super.key});
  final ApiClient api;
  final String pointId;
  @override
  State<MonitoringPage> createState() => _MonitoringPageState();
}

class _MonitoringPageState extends State<MonitoringPage>
    with WidgetsBindingObserver {
  Timer? timer;
  bool busy = false;
  bool active = true;
  String interval = 'hour';
  String? error;
  String? cursor;
  Map<String, Object?>? live;
  Map<String, Object?>? usage;
  List<Map<String, Object?>> rows = [];
  late DateTime windowEnd;

  @override
  void initState() {
    super.initState();
    windowEnd = DateTime.now().toUtc();
    WidgetsBinding.instance.addObserver(this);
    unawaited(load());
    if (!widget.api.environment.isPreview) {
      timer = Timer.periodic(const Duration(seconds: 10), (_) {
        if (active && !busy && mounted) {
          unawaited(load());
        }
      });
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    active = state == AppLifecycleState.resumed;
    if (active && !busy) {
      unawaited(load());
    }
  }

  @override
  void dispose() {
    timer?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  Future<void> load({bool more = false}) async {
    if (busy || !mounted) {
      return;
    }
    if (!more) {
      windowEnd = DateTime.now().toUtc();
    }
    final previous = more
        ? List<Map<String, Object?>>.of(rows)
        : <Map<String, Object?>>[];
    final next = more ? cursor : null;
    setState(() {
      busy = true;
      error = null;
      live = null;
      usage = null;
      rows = [];
      cursor = null;
    });
    final start = windowEnd.subtract(
      Duration(
        days: switch (interval) {
          'hour' => 1,
          'day' => 30,
          _ => 365,
        },
      ),
    );
    try {
      final path = 'monitoring-points/${widget.pointId}';
      final values = await Future.wait([
        widget.api.request('GET', '$path/live'),
        widget.api.request(
          'GET',
          '$path/usage',
          query: {
            'interval': interval,
            'start': start.toIso8601String(),
            // Include the current bin; the service returns only partial observations.
            'end': windowEnd.add(const Duration(seconds: 1)).toIso8601String(),
            'limit': '50',
            'cursor': ?next,
          },
        ),
      ]);
      if (!mounted) {
        return;
      }
      final items = values[1]['items'] as List;
      setState(() {
        live = values[0];
        usage = values[1];
        rows = [
          ...previous,
          ...items.map((row) => Map<String, Object?>.from(row as Map)),
        ];
        cursor = values[1]['next_cursor'] as String?;
        busy = false;
      });
    } on Exception catch (failure) {
      if (!mounted) {
        return;
      }
      if (failure is ApiFailure && {401, 403, 404}.contains(failure.status)) {
        timer?.cancel();
      }
      setState(() {
        busy = false;
        error = failure is ApiFailure
            ? failure.message
            : 'Monitoring data unavailable.';
        // Both live and history were cleared before the request; denial keeps them cleared.
      });
    }
  }

  String time(Object? value) {
    final at = DateTime.tryParse(value?.toString() ?? '');
    if (at == null) {
      return 'Unknown';
    }
    final local = at.toUtc().add(const Duration(hours: 8));
    return '${local.toIso8601String().substring(0, 19).replaceFirst('T', ' ')} MYT';
  }

  Widget metric(String label, Object? value, String unit, double width) =>
      SizedBox(
        width: width,
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label),
                Text(
                  '${value ?? 'Unknown'} $unit',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
              ],
            ),
          ),
        ),
      );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Electricity monitoring'),
      actions: [
        IconButton(
          onPressed: busy ? null : () => unawaited(load()),
          icon: const Icon(Icons.refresh),
          tooltip: 'Refresh monitoring',
        ),
      ],
    ),
    body: busy
        ? const LoadingView()
        : error != null
        ? ErrorView(message: error!, onRetry: () => unawaited(load()))
        : live == null
        ? const LoadingView()
        : content(context),
  );

  Widget content(BuildContext context) {
    final latest = live!['latest'];
    final reading = latest is Map
        ? Map<String, Object?>.from(latest)
        : <String, Object?>{};
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(
          live!['name']?.toString() ?? 'Monitoring point',
          style: Theme.of(context).textTheme.headlineSmall,
        ),
        Text(
          !widget.api.environment.isStaging ||
                  reading['provenance'] == 'LOCAL_SIMULATOR'
              ? 'SIMULATION · Test data, not verified physical measurements'
              : reading.isEmpty
              ? 'STAGING · No sensor readings available'
              : 'STAGING · Unverified data source; physical measurement not confirmed',
        ),
        Text('Reporting: ${live!['freshness']} · Quality: ${live!['quality']}'),
        Text('Device: ${live!['device_label'] ?? 'No assigned device'}'),
        Text('Last observation: ${time(reading['measured_at'])}'),
        Text('Server received: ${time(reading['received_at'])}'),
        Text('Live projection: ${live!['projection_status']}'),
        if (live!['quality'] == 'QUARANTINED')
          const Text(
            'Counter continuity is unknown. This epoch requires reconciliation; last accepted values are shown.',
          ),
        const SizedBox(height: 12),
        if (reading.isEmpty)
          const Text(
            'No accepted readings for the current assignment. Values and connection are unknown.',
          ),
        LayoutBuilder(
          builder: (context, constraints) {
            final width =
                (constraints.maxWidth - 16) /
                    (constraints.maxWidth >= 800 ? 4 : 2) -
                4;
            return Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                metric('Voltage', reading['voltage_v'], 'V', width),
                metric('Current', reading['current_a'], 'A', width),
                metric('Active power', reading['power_w'], 'W', width),
                metric(
                  'Raw cumulative energy',
                  reading['cumulative_kwh'],
                  'kWh',
                  width,
                ),
              ],
            );
          },
        ),
        const Text(
          'Cumulative counter includes its installation baseline. Zero watts and stale reporting do not establish supply state. Supply: UNKNOWN.',
        ),
        const SizedBox(height: 24),
        Text(
          'Observed usage history',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const Text(
          'Asia/Kuala_Lumpur · Partial observed kWh only. Missing periods are unknown, not zero. Coverage is unverified; points cannot safely be added into a property total.',
        ),
        if (usage?['has_quarantined_epochs'] == true)
          const Text(
            'This point has quarantined counter evidence. Some usage remains unknown.',
          ),
        const SizedBox(height: 12),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'hour', label: Text('Hourly')),
            ButtonSegment(value: 'day', label: Text('Daily')),
            ButtonSegment(value: 'month', label: Text('Monthly')),
          ],
          selected: {interval},
          onSelectionChanged: (selection) {
            setState(() => interval = selection.single);
            unawaited(load());
          },
        ),
        const SizedBox(height: 12),
        if (rows.isEmpty)
          const Text(
            'No observed usage in these intervals. Coverage: UNKNOWN.',
          ),
        if (rows.isNotEmpty) ...[
          SectionCard(
            title: 'Observed usage chart',
            child: ObservedUsageChart(rows: rows),
          ),
          const SizedBox(height: 16),
        ],
        if (rows.isNotEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Table(
                children: [
                  const TableRow(
                    children: [
                      Text('Period (MYT)'),
                      Text('Observed kWh'),
                      Text('Data quality'),
                    ],
                  ),
                  ...rows.map(
                    (row) => TableRow(
                      children: [
                        Text('${row['local_label']}'),
                        Text('${row['observed_kwh']} kWh'),
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('PARTIAL · revision ${row['revision']}'),
                            if (row['has_unallocated'] == true)
                              const Text(
                                'Boundary-spanning energy is unallocated; this period total is unknown.',
                              ),
                            if (row['has_gaps'] == true)
                              const Text('Reporting gaps present.'),
                          ],
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        if (cursor != null)
          OutlinedButton(
            onPressed: () => unawaited(load(more: true)),
            child: const Text('More intervals'),
          ),
      ],
    );
  }
}
