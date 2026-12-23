import 'dart:async';

import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../management/management.dart' show Data, failure;
import '../monitoring/provenance.dart';

String analysisMethod(Object? method) => switch (method) {
  'RIDGE_REGRESSION' => 'Trained ridge regression',
  'LAST_VALUE' => 'Last-observation baseline',
  'MOVING_MEAN_7' => 'Seven-day mean baseline',
  'SEASONAL_NAIVE_7' => 'Weekly seasonal baseline',
  _ => 'Unavailable',
};

Data checkedAnalysis(Data value) {
  final dataset = value['dataset'];
  if (value['advisory_only'] != true ||
      value['non_posting'] != true ||
      value['target'] != 'OBSERVED_ALLOCATED_DAILY_KWH_NOT_TOTAL_CONSUMPTION' ||
      !{
        'AVAILABLE_EXPERIMENTAL',
        'INSUFFICIENT_HISTORY',
      }.contains(value['status']) ||
      dataset is! Map ||
      dataset['coverage'] != 'PARTIAL_UNVERIFIED_NOT_TOTAL_USAGE' ||
      dataset['imputation'] != 'NONE' ||
      (value['status'] == 'AVAILABLE_EXPERIMENTAL' &&
          value['prediction'] is! Map) ||
      (value['status'] == 'INSUFFICIENT_HISTORY' &&
          value['prediction'] != null)) {
    throw const ApiFailure(
      'Unexpected analysis evidence. Refresh before continuing.',
      status: 503,
    );
  }
  return value;
}

class AnalysisPage extends StatefulWidget {
  const AnalysisPage({
    required this.api,
    required this.pointId,
    this.consumer = false,
    super.key,
  });
  final ApiClient api;
  final String pointId;
  final bool consumer;
  @override
  State<AnalysisPage> createState() => _AnalysisPageState();
}

class _AnalysisPageState extends State<AnalysisPage> {
  Data? data;
  List<Data> saved = [];
  Timer? scopePoll;
  String? error;
  bool busy = false, denied = false;
  int revision = 0;
  String get base => 'monitoring-points/${widget.pointId}/analysis';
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

  Future<void> checkScope() async {
    if (!mounted || busy || denied) return;
    try {
      await widget.api.request('GET', '$base/access');
    } on ApiFailure catch (e) {
      if (!mounted) return;
      revision++;
      scopePoll?.cancel();
      scopePoll = null;
      setState(() {
        data = null;
        saved = [];
        error = failure(e);
        denied = [401, 403, 404].contains(e.status);
      });
    }
  }

  Future<void> load({bool persist = false}) async {
    if (!local || busy || denied) return;
    final request = ++revision;
    setState(() {
      busy = true;
      error = null;
      data = null;
      saved = [];
    });
    try {
      final cap = await widget.api.request('GET', 'analysis/capabilities');
      if (cap['enabled'] != true ||
          cap['advisory_only'] != true ||
          cap['financial_authority'] != false ||
          cap['physical_control'] != false ||
          cap['external_delivery'] != false) {
        throw const ApiFailure(
          'Local advisory analysis is unavailable.',
          status: 409,
        );
      }
      final result = checkedAnalysis(
        await widget.api.request(
          persist ? 'POST' : 'GET',
          persist ? '$base/evaluate' : base,
          body: persist ? <String, dynamic>{} : null,
        ),
      );
      final history = await widget.api.request(
        'GET',
        '$base/history',
        query: {'limit': '3'},
      );
      if (!mounted || revision != request) return;
      setState(() {
        data = result;
        saved = (history['items'] as List)
            .map((row) => Data.from(row as Map))
            .toList();
      });
      scopePoll ??= Timer.periodic(
        const Duration(seconds: 15),
        (_) => checkScope(),
      );
    } on ApiFailure catch (e) {
      if (!mounted || revision != request) return;
      setState(() {
        data = null;
        saved = [];
        error = failure(e);
        denied = [401, 403, 404].contains(e.status);
      });
      if (denied) scopePoll?.cancel();
    } finally {
      if (mounted && revision == request) setState(() => busy = false);
    }
  }

  Widget panel(String title, Widget child, {String? subtitle}) => Padding(
    padding: const EdgeInsets.only(bottom: 16),
    child: SectionCard(title: title, subtitle: subtitle, child: child),
  );

  @override
  Widget build(BuildContext context) {
    final dataset = data?['dataset'] as Map?;
    final prediction = data?['prediction'] as Map?;
    final cost = data?['estimated_cost'] as Map?;
    final events = data?['anomalies'] as List? ?? [];
    final series = dataset?['series'] as List? ?? [];
    if (widget.consumer) {
      return Scaffold(
        appBar: AppBar(title: const Text('AI Insights')),
        body: busy
            ? const LoadingView()
            : error != null
            ? ErrorView(message: error!, onRetry: load)
            : ProductBody(
                children: [
                  const Notice(
                    'Advisory only. Analysis never controls funds or electricity. Missing history is not a normal-state result.',
                  ),
                  SectionCard(
                    title: 'Usage Forecast',
                    child: Text(
                      prediction == null
                          ? 'More usage history is needed.'
                          : "Estimated next observed day: ${prediction['next_day_observed_kwh']} kWh · ${formatDate(data?['forecast_date'])}",
                    ),
                  ),
                  const SizedBox(height: 20),
                  SectionCard(
                    title: 'Unusual Usage',
                    child: Text(
                      data == null
                          ? 'Usage analysis unavailable.'
                          : events.isNotEmpty
                          ? 'Unusual usage detected in recorded history.'
                          : (dataset?['consecutive_days_through_yesterday']
                                    is int &&
                                (dataset!['consecutive_days_through_yesterday']
                                        as int) >=
                                    15)
                          ? 'No unusual usage detected in the analysed history.'
                          : 'More usage history is needed.',
                    ),
                  ),
                  const SizedBox(height: 20),
                  SectionCard(
                    title: 'Energy Insights',
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (final insight in data?['insights'] as List? ?? [])
                          Text('$insight'),
                        if (data == null)
                          const Text('Usage analysis unavailable.'),
                      ],
                    ),
                  ),
                ],
              ),
      );
    }
    return Scaffold(
      appBar: AppBar(
        title: const Text('Energy insights'),
        actions: [
          IconButton(
            onPressed: !local || busy || denied ? null : load,
            tooltip: 'Refresh analysis',
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(12),
            child: Notice(
              '${data == null ? '' : '${telemetryOriginLabel(data!)}\n'}'
              'ADVISORY ONLY · Partial observed history. No bills, wallet deductions or electricity commands.',
            ),
          ),
          Expanded(
            child: ProductBody(
              children: [
                if (!local)
                  const SizedBox(
                    height: 200,
                    child: EmptyView(
                      title: 'Analysis unavailable',
                      message: 'Local analysis is not enabled.',
                    ),
                  )
                else if (busy)
                  const SizedBox(
                    height: 180,
                    child: Center(child: CircularProgressIndicator()),
                  )
                else if (error != null)
                  SizedBox(
                    height: 200,
                    child: ErrorView(
                      message: error!,
                      onRetry: denied ? null : load,
                    ),
                  )
                else if (data != null) ...[
                  PageHeading(
                    'Understand observed usage',
                    '${dataset!['consecutive_days_through_yesterday']} consecutive eligible days; '
                        '${dataset['minimum_training_days']} required. Missing data stays unknown.',
                  ),
                  if (prediction == null)
                    panel(
                      'Not enough comparable history',
                      const Text(
                        'No forecast is available. Keep collecting scoped observations. '
                        'Missing, gapped, quarantined or earlier-binding days cannot train the model.',
                      ),
                    )
                  else ...[
                    panel(
                      'Experimental observed-usage estimate',
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${prediction['next_day_observed_kwh']} kWh',
                            style: Theme.of(context).textTheme.headlineMedium,
                          ),
                          Text(
                            'Period: ${formatDate(data!['forecast_date'])} · one day after the final history day',
                          ),
                          Text(analysisMethod(prediction['selected_method'])),
                          const SizedBox(height: 12),
                          const Text(
                            'This estimates allocated observations under comparable reporting, '
                            'not complete household consumption. No calibrated prediction interval is available.',
                          ),
                          if (cost != null) ...[
                            const SizedBox(height: 12),
                            Text(
                              'Experimental custom-rate estimate: '
                              '${cost['estimated_sen']} sen',
                            ),
                            const Text(
                              'Not an official bill or a Home Wallet deduction.',
                            ),
                          ] else
                            const Text(
                              'Cost estimate: unavailable without an applicable verified custom rate.',
                            ),
                        ],
                      ),
                    ),
                    panel(
                      'Chronological evaluation',
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'Earlier data fits the model. Validation chooses the method. '
                            'The later held-out test does not choose it. A baseline may win.',
                          ),
                          const SizedBox(height: 12),
                          for (final entry
                              in (prediction['held_out_test'] as Map).entries)
                            Padding(
                              padding: const EdgeInsets.only(bottom: 10),
                              child: Text(
                                '${analysisMethod(entry.key)}\nMAE ${entry.value['mae_kwh']} kWh · '
                                'RMSE ${entry.value['rmse_kwh']} kWh · ${entry.value['count']} test days',
                              ),
                            ),
                          const Text(
                            'Synthetic-only evaluation does not establish real-world predictive accuracy.',
                          ),
                        ],
                      ),
                    ),
                  ],
                  panel(
                    'Statistical anomaly history',
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Causal median/MAD with past-week checks · statistical advice, not an ML fault detector.',
                        ),
                        if (events.isEmpty)
                          const Text(
                            'No statistical anomalies in the eligible observed window.',
                          ),
                        for (final row in events)
                          ListTile(
                            contentPadding: EdgeInsets.zero,
                            title: Text(
                              '${formatDate(row['date'])} · ${row['observed_kwh']} observed kWh',
                            ),
                            subtitle: const Text(
                              'Review unusual observed usage. No appliance or safety diagnosis.',
                            ),
                          ),
                      ],
                    ),
                  ),
                  panel(
                    'Recent observations',
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Every value remains partial. Unknown is never replaced with zero.',
                        ),
                        for (final row in series.skip(
                          series.length > 7 ? series.length - 7 : 0,
                        ))
                          Padding(
                            padding: const EdgeInsets.symmetric(vertical: 6),
                            child: Text(
                              '${formatDate(row['date'])}: ${row['observed_kwh'] == null ? 'Unknown' : '${row['observed_kwh']} observed kWh'}',
                            ),
                          ),
                      ],
                    ),
                  ),
                  panel(
                    'Practical review',
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (final insight in data!['insights'] as List)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: Text('$insight'),
                          ),
                        const Text(
                          'Low-credit percentage and credit-depletion predictions await approved financial policy.',
                        ),
                      ],
                    ),
                  ),
                  OutlinedButton.icon(
                    onPressed: () => load(persist: true),
                    icon: const Icon(Icons.save_outlined),
                    label: const Text('Save evaluation'),
                  ),
                  const SizedBox(height: 16),
                  if (saved.isNotEmpty)
                    panel(
                      'Saved evaluations',
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'Up to three records in stable event order; not necessarily newest first.',
                          ),
                          for (final row in saved)
                            Text(
                              '${formatMyt(row['evaluated_at'])} · '
                              '${analysisMethod((row['prediction'] as Map?)?['selected_method'])}',
                            ),
                        ],
                      ),
                    ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}
