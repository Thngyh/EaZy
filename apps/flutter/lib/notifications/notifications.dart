import 'dart:async';

import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../management/management.dart' show Data, failure;
import '../monitoring/provenance.dart';

String notificationCategory(Object? value) => switch (value) {
  'RULE_BASED_ALERT' => 'Rule-based alert',
  'STATISTICAL_ANOMALY' => 'Statistical advice',
  'DEVICE_OR_DATA_QUALITY_FAULT' => 'Reporting / data quality',
  'SYNTHETIC_DEMONSTRATION' => 'Fictional demonstration',
  _ => 'Unverified notification category',
};
String deliveryLabel(Object? value) => switch (value) {
  'READY' => 'Not simulated yet',
  'IN_FLIGHT' => 'Mock attempt pending',
  'FAILED' => 'Mock failed; bounded retry available',
  'SIMULATED_DELIVERED' => 'Mock receipt recorded · no external delivery',
  _ => 'Unknown mock state',
};

class NotificationsPage extends StatefulWidget {
  const NotificationsPage({
    required this.api,
    required this.pointId,
    super.key,
  });
  final ApiClient api;
  final String pointId;
  @override
  State<NotificationsPage> createState() => _NotificationsPageState();
}

class _NotificationsPageState extends State<NotificationsPage> {
  List<Data> items = [];
  final sourceCursors = <String, String?>{};
  String? cursor, error;
  bool busy = false, denied = false;
  Timer? scopePoll;
  int revision = 0;
  String get base => 'monitoring-points/${widget.pointId}/notifications';
  bool get local =>
      widget.api.environment.analysisEnabled &&
      widget.api.environment.simulationEnabled;

  @override
  void initState() {
    super.initState();
    if (local) load();
  }

  @override
  void dispose() {
    scopePoll?.cancel();
    super.dispose();
  }

  Future<void> load({
    bool more = false,
    bool sync = false,
    String? action,
    String? id,
  }) async {
    if (!local || busy || denied) return;
    final generation = ++revision;
    final previous = more ? List<Data>.of(items) : <Data>[];
    final next = more ? cursor : null;
    setState(() {
      busy = true;
      error = null;
      items = [];
      cursor = null;
    });
    try {
      final cap = await widget.api.request('GET', 'analysis/capabilities');
      if (cap['enabled'] != true ||
          cap['external_delivery'] != false ||
          cap['physical_control'] != false ||
          cap['financial_authority'] != false) {
        throw const ApiFailure(
          'Local mock-only notifications are unavailable.',
          status: 409,
        );
      }
      if (action != null && id != null) {
        await widget.api.request('POST', '$base/$id/$action', body: {});
      }
      if (sync) {
        for (final source in [
          'RULE_ALERTS',
          'ANALYSIS',
          if (widget.api.environment.controlDemoEnabled) 'CONTROL_DEMO',
        ]) {
          final result = await widget.api.request(
            'POST',
            '$base/refresh',
            body: {'source': source, 'cursor': ?sourceCursors[source]},
          );
          sourceCursors[source] = result['next_cursor'] as String?;
        }
      }
      final result = await widget.api.request(
        'GET',
        base,
        query: {'limit': '20', 'cursor': ?next},
      );
      if (result['external_delivery'] != false) {
        throw const ApiFailure(
          'Unexpected notification delivery boundary.',
          status: 503,
        );
      }
      final rows = (result['items'] as List)
          .map((row) => Data.from(row as Map))
          .toList();
      if (rows.any((row) => row['channel'] != 'MOCK_ONLY')) {
        throw const ApiFailure(
          'Only mock delivery is supported here.',
          status: 503,
        );
      }
      if (!mounted || generation != revision) return;
      setState(() {
        items = [...previous, ...rows];
        cursor = result['next_cursor'] as String?;
      });
      scopePoll ??= Timer.periodic(
        const Duration(seconds: 15),
        (_) => checkScope(),
      );
    } on ApiFailure catch (e) {
      if (!mounted || generation != revision) return;
      setState(() {
        items = [];
        cursor = null;
        error = failure(e);
        denied = [401, 403, 404].contains(e.status);
      });
      if (denied) scopePoll?.cancel();
    } finally {
      if (mounted && generation == revision) setState(() => busy = false);
    }
  }

  Future<void> checkScope() async {
    if (!mounted || busy || denied) return;
    try {
      await widget.api.request(
        'GET',
        'monitoring-points/${widget.pointId}/analysis/access',
      );
    } on ApiFailure catch (e) {
      if (!mounted) return;
      revision++;
      scopePoll?.cancel();
      scopePoll = null;
      setState(() {
        items = [];
        cursor = null;
        error = failure(e);
        denied = [401, 403, 404].contains(e.status);
      });
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Point notifications'),
      actions: [
        IconButton(
          onPressed: !local || busy || denied ? null : load,
          tooltip: 'Reload inbox',
          icon: const Icon(Icons.refresh),
        ),
      ],
    ),
    body: Column(
      children: [
        const Padding(
          padding: EdgeInsets.all(12),
          child: Notice(
            'LOCAL NOTIFICATIONS · Durable in-app history. Delivery is mock-only; no external push is sent.',
          ),
        ),
        Expanded(
          child: ProductBody(
            children: [
              if (!local)
                const SizedBox(
                  height: 200,
                  child: EmptyView(
                    title: 'Notifications unavailable',
                    message: 'Local notifications are not enabled.',
                  ),
                )
              else if (busy)
                const SizedBox(
                  height: 180,
                  child: Center(child: CircularProgressIndicator()),
                )
              else ...[
                if (error != null)
                  SizedBox(
                    height: 200,
                    child: ErrorView(
                      message: error!,
                      onRetry: denied ? null : load,
                    ),
                  ),
                if (!denied) ...[
                  const PageHeading(
                    'Your point history',
                    'Refresh pulls one bounded page from each source. Messages remain private to your account and current point scope.',
                  ),
                  OutlinedButton.icon(
                    onPressed: () => load(sync: true),
                    icon: const Icon(Icons.sync),
                    label: const Text('Refresh notification history'),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Rule evaluation and saved statistical analysis create the source evidence. '
                    'This inbox does not run a background scheduler. Low-credit threshold decisions await approved policy.',
                  ),
                  if (sourceCursors.values.any((value) => value != null))
                    const Text(
                      'More source evidence remains. Refresh again to continue the bounded pull.',
                    ),
                  const SizedBox(height: 20),
                  if (items.isEmpty && error == null)
                    const SizedBox(
                      height: 160,
                      child: EmptyView(
                        title: 'No saved notifications',
                        message: 'No notifications saved for this account and point.',
                      ),
                    ),
                  for (final row in items)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 16),
                      child: SectionCard(
                        title: '${row['title']}',
                        subtitle: notificationCategory(row['category']),
                        icon: row['read_at'] == null
                            ? Icons.mark_email_unread_outlined
                            : Icons.drafts_outlined,
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('${row['message']}'),
                            Text(telemetryOriginLabel(row)),
                            const SizedBox(height: 10),
                            Text('Recorded: ${formatMyt(row['created_at'])}'),
                            Text(deliveryLabel(row['delivery_status'])),
                            Text(
                              '${row['attempts']} of 3 mock attempts · ${row['read_at'] == null ? 'Unread' : 'Read'}',
                            ),
                            const SizedBox(height: 12),
                            Wrap(
                              spacing: 12,
                              runSpacing: 8,
                              children: [
                                if (row['read_at'] == null)
                                  OutlinedButton(
                                    onPressed: () => load(
                                      action: 'read',
                                      id: '${row['id']}',
                                    ),
                                    child: const Text('Mark read'),
                                  ),
                                if (row['delivery_status'] !=
                                        'SIMULATED_DELIVERED' &&
                                    row['delivery_status'] != 'IN_FLIGHT' &&
                                    (row['attempts'] as int) < 3)
                                  OutlinedButton(
                                    onPressed: () => load(
                                      action: 'deliver-mock',
                                      id: '${row['id']}',
                                    ),
                                    child: const Text('Simulate delivery'),
                                  ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  if (cursor != null)
                    OutlinedButton(
                      onPressed: () => load(more: true),
                      child: const Text('Load more notifications'),
                    ),
                ],
              ],
            ],
          ),
        ),
      ],
    ),
  );
}
