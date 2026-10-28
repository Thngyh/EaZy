import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/states.dart';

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
        widget.api.request('GET', '$path/billing/preview'),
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
          'rate_rm_per_kwh': mode == 'CUSTOM_FIXED_RATE'
              ? rate.text
              : null,
          'effective_month':
              '${month.year.toString().padLeft(4, '0')}-${month.month.toString().padLeft(2, '0')}',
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
                  if (pricing != null) ...[
                    const SizedBox(height: 12),
                    Text('Pricing revision: ${pricing!['version']}'),
                    Text('Active: ${(pricing!['active'] as Map?)?['mode'] ?? 'Not configured'}'),
                    Text('Scheduled: ${(pricing!['scheduled'] as Map?)?['effective_month'] ?? 'None'}'),
                    Text('Historical revisions: ${(pricing!['history'] as List).length}'),
                  ],
                  if (preview != null) ...[
                    const SizedBox(height: 16),
                    Text(
                      'Observed electricity cost · ${preview!['period_key']}',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    Text('Observed kWh: ${preview!['observed_kwh'] ?? 'Unknown'}'),
                    Text('Data completeness: ${preview!['usage_completeness']}'),
                    Text('Calculation: ${preview!['calculation_availability']}'),
                    Text(
                      preview!['rounded_preview_sen'] == null
                          ? 'Estimated cost unavailable'
                          : 'Observed subtotal preview: RM${((preview!['rounded_preview_sen'] as int) / 100).toStringAsFixed(2)}',
                    ),
                    Text('Unrounded RM: ${preview!['unrounded_cost_rm'] ?? 'Unavailable'}'),
                    Text('Aggregate revision: ${preview!['aggregate_revision'] ?? 'Unknown'}'),
                    Text('Rate version: ${preview!['rate_version_id'] ?? 'Unavailable'}'),
                    for (final warning in preview!['warnings'] as List)
                      Text('Notice: $warning'),
                    const Text('PARTIAL observations are not a complete monthly bill.'),
                    const Text('TNB-based estimate — not an official TNB bill.'),
                  ],
                  if (widget.owner && pricing != null) ...[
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
                          child: Text('TNB Domestic General (verification pending)'),
                        ),
                      ],
                      onChanged: (value) => setState(() => mode = value!),
                    ),
                    if (mode == 'CUSTOM_FIXED_RATE')
                      TextField(
                        controller: rate,
                        keyboardType: const TextInputType.numberWithOptions(decimal: true),
                        decoration: const InputDecoration(
                          labelText: 'Custom rate (RM/kWh, up to 6 decimals)',
                        ),
                      ),
                    const SizedBox(height: 8),
                    OutlinedButton(
                      onPressed: () async {
                        final now = DateTime.now();
                        final first = DateTime(now.year, now.month + 1);
                        final selected = await showDatePicker(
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
                  if (error != null) Text(error!),
                ],
              ),
  );
}
