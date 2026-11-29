import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../management/management.dart' show Data, failure;

class AlertsPage extends StatefulWidget {
  const AlertsPage({
    required this.api,
    required this.pointId,
    required this.owner,
    super.key,
  });
  final ApiClient api;
  final String pointId;
  final bool owner;
  @override
  State<AlertsPage> createState() => _AlertsPageState();
}

class _AlertsPageState extends State<AlertsPage> {
  static const kinds = [
    'HIGH_POWER',
    'POWER_INCREASE',
    'SUSTAINED_HIGH',
    'STALE_REPORTING',
  ];
  final fields = List.generate(4, (_) => TextEditingController());
  final cooldown = TextEditingController(text: '300');
  final duration = TextEditingController(text: '60');
  List<bool> enabled = List.filled(4, false);
  Data? config, evaluation;
  List<Data> events = [];
  bool busy = false;
  String? error, cursor;
  String get base => 'monitoring-points/${widget.pointId}';

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    for (final field in fields) {
      field.dispose();
    }
    cooldown.dispose();
    duration.dispose();
    super.dispose();
  }

  Future<void> load({bool more = false, bool evaluate = false}) async {
    if (busy) return;
    final previous = more ? List<Data>.of(events) : <Data>[];
    final next = more ? cursor : null;
    setState(() {
      busy = true;
      error = null;
      events = [];
      cursor = null;
      config = null;
      evaluation = null;
    });
    try {
      final checked = evaluate
          ? await widget.api.request('POST', '$base/alerts/evaluate', body: {})
          : null;
      final results = await Future.wait([
        widget.api.request('GET', '$base/alert-rules'),
        widget.api.request(
          'GET',
          '$base/alerts',
          query: {'limit': '50', 'cursor': ?next},
        ),
      ]);
      if (!mounted) return;
      setState(() {
        config = results[0];
        evaluation = checked;
        events = [
          ...previous,
          ...(results[1]['items'] as List).map((e) => Data.from(e as Map)),
        ];
        events.sort((a, b) => '${b['event_at']}'.compareTo('${a['event_at']}'));
        cursor = results[1]['next_cursor'] as String?;
        for (var i = 0; i < kinds.length; i++) {
          final matching = (config!['rules'] as List)
              .where((r) => r['kind'] == kinds[i])
              .firstOrNull;
          enabled[i] = matching?['enabled'] == true;
          fields[i].text =
              '${matching?['threshold'] ?? (i == 3 ? '120' : '1000')}';
        }
        final rules = config!['rules'] as List;
        if (rules.isNotEmpty) {
          cooldown.text = '${rules.first['cooldown_seconds']}';
        }
        final sustained = rules
            .where((r) => r['kind'] == 'SUSTAINED_HIGH')
            .firstOrNull;
        duration.text = '${sustained?['duration_seconds'] ?? 60}';
      });
    } on Exception catch (e) {
      if (mounted) setState(() => error = failure(e));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> save() async {
    if (busy || config == null) return;
    final seconds = int.tryParse(cooldown.text);
    final sustained = int.tryParse(duration.text);
    if (seconds == null ||
        seconds < 30 ||
        seconds > 86400 ||
        sustained == null ||
        sustained < 10 ||
        sustained > 3600) {
      setState(
        () => error = 'Use a cooldown of 30–86400 seconds and sustained duration of 10–3600 seconds.',
      );
      return;
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await widget.api.request(
        'PATCH',
        '$base/alert-rules',
        body: {
          'expected_version': config!['version'],
          'rules': [
            for (var i = 0; i < kinds.length; i++)
              if (enabled[i])
                {
                  'kind': kinds[i],
                  'threshold': fields[i].text.trim(),
                  'enabled': true,
                  'duration_seconds': sustained,
                  'cooldown_seconds': seconds,
                },
          ],
        },
      );
      if (!mounted) return;
      setState(() => busy = false);
      await load();
    } on Exception catch (e) {
      if (mounted) {
        setState(() {
          busy = false;
          error = failure(e);
          events = [];
          config = null;
          evaluation = null;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Point alerts'),
      actions: [
        IconButton(
          onPressed: busy ? null : load,
          tooltip: 'Refresh alert history',
          icon: const Icon(Icons.refresh),
        ),
      ],
    ),
    body: busy
        ? const LoadingView()
        : ListView(
            padding: const EdgeInsets.all(20),
            children: [
              if (widget.api.environment.isPreview)
                const Notice(
                  'DEMO MODE — SIMULATED DATA. Readings, detections and estimated prices are invented; no monitoring worker, billing or device operation runs.',
                ),
              const PageHeading(
                'Rules & detection history',
                'Deterministic rules · in-app only · no AI or power control',
              ),
              const Notice(
                'Only accepted observations are evaluated. Stale connectivity is separate from electrical consumption. Detections are historical evidence, not confirmed faults.',
              ),
              const SizedBox(height: 20),
              if (error != null)
                SizedBox(
                  height: 320,
                  child: ErrorView(message: error!, onRetry: load),
                ),
              if (config != null) ...[
                SectionCard(
                  title: 'Point rules · revision ${config!['version']}',
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (widget.owner &&
                          !widget.api.environment.isPreview) ...[
                        for (var i = 0; i < kinds.length; i++) ...[
                          CheckboxListTile(
                            contentPadding: EdgeInsets.zero,
                            value: enabled[i],
                            title: Text(kinds[i].replaceAll('_', ' ')),
                            onChanged: (v) =>
                                setState(() => enabled[i] = v == true),
                          ),
                          if (enabled[i])
                            TextField(
                              controller: fields[i],
                              keyboardType: TextInputType.number,
                              decoration: InputDecoration(
                                labelText:
                                    '${kinds[i]} threshold (${i == 3 ? 'seconds' : 'W'})',
                              ),
                            ),
                        ],
                        const SizedBox(height: 12),
                        TextField(
                          controller: duration,
                          keyboardType: TextInputType.number,
                          decoration: const InputDecoration(
                            labelText: 'Sustained duration (seconds)',
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextField(
                          controller: cooldown,
                          keyboardType: TextInputType.number,
                          decoration: const InputDecoration(
                            labelText: 'Cooldown per rule (seconds)',
                          ),
                        ),
                        const SizedBox(height: 16),
                        FilledButton(
                          onPressed: save,
                          child: const Text('Save point rules'),
                        ),
                      ] else ...[
                        Text(
                          widget.api.environment.isPreview
                              ? 'Read-only synthetic rule configuration. No rule worker runs in Preview.'
                              : 'Owner manages rules. Your access is limited to this approved point.',
                        ),
                        for (final rule in config!['rules'] as List)
                          Text(
                            '${rule['kind']} · threshold ${rule['threshold']} · cooldown ${rule['cooldown_seconds']}s',
                          ),
                      ],
                      const SizedBox(height: 16),
                      OutlinedButton(
                        onPressed: () => load(evaluate: true),
                        child: Text(
                          widget.api.environment.isPreview
                              ? 'Reload demo detections'
                              : 'Evaluate accepted evidence',
                        ),
                      ),
                      const Text(
                        'Evaluation runs only on this action or the local operator command. Up to 128 samples; insufficient evidence never proves sustained usage. No background notification service.',
                      ),
                      if (evaluation != null)
                        Text(
                          '${evaluation!['evidence_status']} · ${evaluation!['samples_examined']} samples · ${(evaluation!['created'] as List).length} new detections',
                        ),
                    ],
                  ),
                ),
                const SizedBox(height: 20),
                SectionCard(
                  title: 'Alert history',
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Text(
                        'Loaded events sorted by event time. Pagination follows stable event IDs; it is not a global newest-first feed.',
                      ),
                      if (events.isEmpty)
                        const Padding(
                          padding: EdgeInsets.all(16),
                          child: Text(
                            'No detections loaded. No fault-free guarantee.',
                          ),
                        ),
                      for (final event in events)
                        ListTile(
                          contentPadding: EdgeInsets.zero,
                          title: Text(
                            '${event['rule']} · ${event['observed_value']} ${event['unit']}',
                          ),
                          subtitle: Text(
                            '${formatMyt(event['event_at'])}\nThreshold ${event['threshold']} · ${event['status']} · ${event['category']}\nPoint ${event['monitoring_point_id']} · rule v${event['rule_version']} · ${event['provenance']}',
                          ),
                        ),
                      if (cursor != null)
                        OutlinedButton(
                          onPressed: () => load(more: true),
                          child: const Text('More alert history'),
                        ),
                    ],
                  ),
                ),
              ],
            ],
          ),
  );
}
