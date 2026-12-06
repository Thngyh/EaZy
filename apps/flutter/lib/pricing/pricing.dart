import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/states.dart';
import '../design/components.dart';

String monthKey(DateTime value) =>
    '${value.year.toString().padLeft(4, '0')}-${value.month.toString().padLeft(2, '0')}';

DateTime malaysiaNow() => DateTime.now().toUtc().add(const Duration(hours: 8));

String rateLabel(Map? revision) => revision == null
    ? 'Not configured'
    : revision['mode'] == 'TNB_DOMESTIC_GENERAL'
    ? 'TNB unverified'
    : 'RM${revision['rate_rm_per_kwh']}/kWh';

/// Stage 5A: informational previews only; never loads or creates a wallet.
class PricingPage extends StatefulWidget {
  const PricingPage({
    required this.api,
    required this.pointId,
    required this.owner,
    super.key,
  });
  final ApiClient api;
  final String pointId;
  final bool owner;

  @override
  State<PricingPage> createState() => _PricingPageState();
}

class _PricingPageState extends State<PricingPage> {
  final rate = TextEditingController();
  bool busy = false;
  Map<String, Object?>? pricing;
  Map<String, Object?>? preview;
  String? error;
  String mode = 'CUSTOM_FIXED_RATE';
  DateTime? effectiveMonth;
  String? selectedPeriod;

  @override
  void initState() {
    super.initState();
    refresh();
  }

  @override
  void dispose() {
    rate.dispose();
    super.dispose();
  }

  Future<void> refresh() async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
      pricing = null;
      preview = null;
    });
    try {
      final path = 'monitoring-points/${widget.pointId}';
      final result = await Future.wait([
        widget.api.request('GET', '$path/pricing'),
        widget.api.request(
          'GET',
          '$path/billing/preview',
          query: selectedPeriod == null ? null : {'period': selectedPeriod!},
        ),
      ]);
      if (mounted) {
        setState(() {
          pricing = result[0];
          preview = result[1];
        });
      }
    } on Exception catch (failure) {
      if (mounted) {
        setState(() {
          error = failure is ApiFailure
              ? failure.message
              : 'Pricing preview unavailable.';
        });
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> choosePeriod() async {
    if (busy) return;
    final today = malaysiaNow();
    final initial = selectedPeriod == null
        ? DateTime(today.year, today.month)
        : DateTime(
            int.parse(selectedPeriod!.substring(0, 4)),
            int.parse(selectedPeriod!.substring(5, 7)),
          );
    final selected = await showDatePicker(
      useRootNavigator: false,
      context: context,
      initialDate: initial,
      firstDate: DateTime(2020),
      lastDate: DateTime(today.year + 5, 12, 31),
      selectableDayPredicate: (day) => day.day == 1,
    );
    if (selected == null || !mounted) return;
    setState(() => selectedPeriod = monthKey(selected));
    await refresh();
  }

  Future<void> configure() async {
    if (busy || !widget.owner || effectiveMonth == null) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final month = effectiveMonth!;
      await widget.api.request(
        'PATCH',
        'monitoring-points/${widget.pointId}/pricing',
        body: {
          'mode': mode,
          'rate_rm_per_kwh': mode == 'CUSTOM_FIXED_RATE' ? rate.text : null,
          'effective_month': monthKey(month),
          'expected_version': pricing!['version'],
        },
      );
    } on Exception catch (failure) {
      if (mounted) {
        setState(() {
          error = failure is ApiFailure
              ? failure.message
              : 'Could not save the pricing schedule.';
        });
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
    if (error == null) await refresh();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Pricing & cost preview'),
      actions: [
        IconButton(
          onPressed: busy ? null : refresh,
          icon: const Icon(Icons.refresh),
          tooltip: 'Refresh pricing',
        ),
      ],
    ),
    body: busy
        ? const LoadingView()
        : error != null && pricing == null
        ? ErrorView(message: error!, onRetry: refresh)
        : ListView(
            padding: const EdgeInsets.all(16),
            children: [
              const Text(
                'SIMULATION · Non-posting preview; no money has been deducted.',
              ),
              if (pricing != null)
                SectionCard(
                  title: 'Pricing policy',
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const SizedBox(height: 12),
                      Text('Pricing revision: ${pricing!['version']}'),
                      Text(
                        'Active: ${(pricing!['active'] as Map?)?['mode'] ?? 'Not configured'}',
                      ),
                      Text(
                        'Scheduled: ${pricing!['scheduled'] == null ? 'None' : formatMonth((pricing!['scheduled'] as Map)['effective_month'])}',
                      ),
                      Text(
                        'Active rate: ${rateLabel(pricing!['active'] as Map?)}',
                      ),
                      Text(
                        'Scheduled rate: ${rateLabel(pricing!['scheduled'] as Map?)}',
                      ),
                      Text(
                        'Rate history (${(pricing!['history'] as List).length})',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      for (final revision in pricing!['history'] as List)
                        Text(
                          'v${revision['version']} · ${revision['mode']} · ${formatMonth(revision['effective_month'])} · ${rateLabel(revision as Map)}${revision['supersedes_id'] == null ? '' : ' · Replaced pending version'}',
                        ),
                    ],
                  ),
                ),
              const SizedBox(height: 24),
              OutlinedButton.icon(
                onPressed: busy ? null : choosePeriod,
                icon: const Icon(Icons.calendar_month_outlined),
                label: Text(
                  'Preview period: ${selectedPeriod == null ? 'Current month' : formatMonth(selectedPeriod)}',
                ),
              ),
              if (preview != null)
                SectionCard(
                  title: 'Observed cost evidence',
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const SizedBox(height: 16),
                      Text(
                        'Observed electricity cost · ${formatMonth(preview!['period_key'])}',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      Text(
                        'Observed kWh: ${preview!['observed_kwh'] ?? 'Unknown'}',
                      ),
                      Text(
                        'Data completeness: ${preview!['usage_completeness']}',
                      ),
                      Text(
                        'Calculation: ${preview!['calculation_availability']}',
                      ),
                      Text(
                        preview!['rounded_preview_sen'] == null
                            ? 'Estimated cost unavailable'
                            : 'Observed subtotal preview: ${formatSen(preview!['rounded_preview_sen'] as int)}',
                      ),
                      Text(
                        'Unrounded RM: ${preview!['unrounded_cost_rm'] ?? 'Unavailable'}',
                      ),
                      Text(
                        'Aggregate revision: ${preview!['aggregate_revision'] ?? 'Unknown'}',
                      ),
                      Text(
                        'Rate version: ${preview!['rate_version_id'] ?? 'Unavailable'}',
                      ),
                      for (final warning in preview!['warnings'] as List)
                        Text('Notice: $warning'),
                      const Text(
                        'PARTIAL observations are not a complete monthly bill.',
                      ),
                      const Text(
                        'Custom-rate preview only when available. TNB calculations remain unverified; this is not an official bill.',
                      ),
                    ],
                  ),
                ),
              const SizedBox(height: 24),
              if (widget.owner && pricing != null)
                SectionCard(
                  title: 'Schedule pricing',
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Divider(),
                      const Text('Owner · schedule future Malaysian month'),
                      DropdownButton<String>(
                        value: mode,
                        isExpanded: true,
                        items: const [
                          DropdownMenuItem(
                            value: 'CUSTOM_FIXED_RATE',
                            child: Text('Custom fixed RM/kWh'),
                          ),
                          DropdownMenuItem(
                            value: 'TNB_DOMESTIC_GENERAL',
                            child: Text(
                              'TNB Domestic General (verification pending)',
                            ),
                          ),
                        ],
                        onChanged: (value) => setState(() => mode = value!),
                      ),
                      if (mode == 'CUSTOM_FIXED_RATE')
                        TextField(
                          controller: rate,
                          keyboardType: const TextInputType.numberWithOptions(
                            decimal: true,
                          ),
                          decoration: const InputDecoration(
                            labelText: 'Custom rate (RM/kWh, up to 6 decimals)',
                          ),
                        ),
                      const SizedBox(height: 8),
                      OutlinedButton(
                        onPressed: () async {
                          final now = malaysiaNow();
                          final first = DateTime(now.year, now.month + 1);
                          final selected = await showDatePicker(
                            useRootNavigator: false,
                            context: context,
                            initialDate: first,
                            firstDate: first,
                            lastDate: DateTime(now.year + 5, 12, 31),
                            selectableDayPredicate: (day) => day.day == 1,
                          );
                          if (selected != null && mounted) {
                            setState(() => effectiveMonth = selected);
                          }
                        },
                        child: Text(
                          effectiveMonth == null
                              ? 'Select future month start'
                              : 'Effective: ${effectiveMonth!.year}-${effectiveMonth!.month.toString().padLeft(2, '0')}-01',
                        ),
                      ),
                      FilledButton(
                        onPressed: effectiveMonth == null ? null : configure,
                        child: const Text('Save scheduled pricing'),
                      ),
                    ],
                  ),
                ),
              if (error != null) Text(error!),
            ],
          ),
  );
}
