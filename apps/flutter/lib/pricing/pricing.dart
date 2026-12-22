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
    ? revision['algorithm_version'] == 'tnb-domestic-rp4-v1'
          ? 'TNB Domestic General'
          : 'TNB unverified'
    : 'RM${revision['rate_rm_per_kwh']}/kWh';

String billingComponentLabel(String key) => switch (key) {
  'custom_usage_sen' => 'Custom Rate electricity charge',
  'energy_sen' => 'Energy charge',
  'capacity_sen' => 'Capacity charge',
  'network_sen' => 'Network charge',
  'eei_sen' => 'Energy efficiency incentive (EEI)',
  'retail_sen' => 'Retail charge',
  'afa_sen' => 'Automatic fuel adjustment (AFA)',
  'kwtbb_sen' => 'Renewable energy fund (KWTBB)',
  'sst_sen' => 'Service tax (SST)',
  'rounding_sen' => 'Rounding adjustment',
  _ => key,
};

String pricingAvailability(Object? value) => switch (value) {
  'AVAILABLE' => 'Estimate available',
  'RATE_NOT_EFFECTIVE' => 'Pricing has not started',
  'AWAITING_RATE_BASELINE' => 'Waiting for readings after pricing starts',
  'NO_MEASURED_DELTA' => 'Waiting for electricity readings',
  'TNB_UNVERIFIED' => 'Tariff information is unavailable for this month',
  'UNRESOLVED_EVIDENCE' => 'Some readings need review',
  _ => 'Cost information unavailable',
};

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

  bool get canStartNow {
    final active = pricing?['active'] as Map?;
    return active == null ||
        (mode == 'TNB_DOMESTIC_GENERAL' &&
            active['mode'] == mode &&
            active['algorithm_version'] != 'tnb-domestic-rp4-v1');
  }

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
                      Text(
                        'Scheduled: ${pricing!['scheduled'] == null ? 'None' : formatMonth((pricing!['scheduled'] as Map)['effective_month'])}',
                      ),
                      Text(
                        'Active rate: ${rateLabel(pricing!['active'] as Map?)}',
                      ),
                      Text(
                        'Scheduled rate: ${rateLabel(pricing!['scheduled'] as Map?)}',
                      ),
                      ExpansionTile(
                        title: Text(
                          'Rate history (${(pricing!['history'] as List).length})',
                        ),
                        children: [
                          Text('Pricing revision: ${pricing!['version']}'),
                          for (final revision in pricing!['history'] as List)
                            ListTile(
                              title: Text(rateLabel(revision as Map)),
                              subtitle: Text(
                                '${formatMonth(revision['effective_month'])} · Version ${revision['version']}${revision['supersedes_id'] == null ? '' : ' · Replaced pending version'}',
                              ),
                            ),
                        ],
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
                  title: 'Electricity cost estimate',
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const SizedBox(height: 16),
                      Text(
                        'Observed electricity cost · ${formatMonth(preview!['period_key'])}',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      Text(
                        'Recorded usage: ${displayQuantity(preview!['observed_kwh'], 'kWh')}',
                      ),
                      if (preview!['billable_kwh'] != null)
                        Text(
                          'Billable usage: ${displayQuantity(preview!['billable_kwh'], 'kWh')}',
                        ),
                      Text(
                        pricingAvailability(
                          preview!['calculation_availability'],
                        ),
                      ),
                      Text(
                        preview!['rounded_preview_sen'] == null
                            ? 'Estimated cost unavailable'
                            : 'Observed subtotal preview: ${formatSen(preview!['rounded_preview_sen'] as int)}',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      if (preview!['billing_coverage'] is Map &&
                          (preview!['billing_coverage']
                                  as Map)['has_unallocated'] ==
                              true)
                        const Notice(
                          'Some readings could not be assigned reliably and were excluded from the bill.',
                        ),
                      if (preview!['components'] is Map)
                        for (final entry
                            in (preview!['components'] as Map).entries)
                          ListTile(
                            contentPadding: EdgeInsets.zero,
                            dense: true,
                            title: Text(
                              billingComponentLabel(entry.key as String),
                            ),
                            trailing: Text(formatSen(entry.value as int)),
                          ),
                      const Text(
                        'Charges are based on eligible readings. Extra TNB monthly charges appear when the month closes.',
                      ),
                      ExpansionTile(
                        title: const Text('Advanced details'),
                        children: [
                          Text(
                            'Data completeness: ${preview!['usage_completeness']}',
                          ),
                          Text(
                            'Calculation: ${preview!['calculation_availability']}',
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
                        ],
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
                      Text(
                        canStartNow
                            ? 'Set pricing for this month or a future month.'
                            : 'Rate changes take effect from a future Malaysian month.',
                      ),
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
                            child: Text('TNB Domestic General'),
                          ),
                        ],
                        onChanged: (value) => setState(() {
                          mode = value!;
                          if (!canStartNow &&
                              effectiveMonth != null &&
                              monthKey(effectiveMonth!) ==
                                  monthKey(malaysiaNow())) {
                            effectiveMonth = null;
                          }
                        }),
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
                          final first = DateTime(
                            now.year,
                            now.month + (canStartNow ? 0 : 1),
                          );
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
                              ? 'Select effective month'
                              : monthKey(effectiveMonth!) ==
                                    monthKey(malaysiaNow())
                              ? 'Effective now · from the first eligible reading'
                              : 'Effective: ${monthKey(effectiveMonth!)}-01',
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
