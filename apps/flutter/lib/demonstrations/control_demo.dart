import 'dart:async';

import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../management/management.dart' show Data;
import '../pricing/pricing.dart';
import '../wallets/wallets.dart' show newKey;

const demoScenarios = <String, String>{
  'POSITIVE_CREDIT': 'Positive fictional credit',
  'ZERO_UNRESOLVED': 'Zero credit · policy pending',
  'ZERO_FIXTURE_EVALUATED': 'Zero credit · fixture evaluated',
  'SAFETY_LOCKED': 'Fictional safety lock',
};

String _supply(Object? value) => switch (value) {
  'ON' => 'On',
  'OFF' => 'Off',
  _ => 'Unknown',
};
String _money(Object? value) {
  if (value is! int || value < 0) return 'Unknown';
  return 'RM${value ~/ 100}.${(value % 100).toString().padLeft(2, '0')}';
}

String _commandLabel(Object? value) => switch (value) {
  'QUEUED' => 'Waiting for simulated delivery',
  'SENT' => 'Simulated delivery received',
  'SIMULATED_CONFIRMED' => 'Fictional observation confirmed',
  'EXPIRED' => 'Demo command expired',
  'SUPERSEDED' => 'Replaced by newer intent',
  'FAILED' => 'Simulated delivery failed',
  _ => 'Unknown',
};

String _activityLabel(Object? value) => switch (value) {
  'SIMULATED_OWNER_STOP' => 'Owner Stop simulated',
  'SIMULATED_RESTORE_REQUESTED' => 'Demo restoration requested',
  'SIMULATED_RESTORE_BLOCKED' => 'Demo restoration blocked',
  'SIMULATED_TOP_UP' => 'Fictional top-up recorded',
  'SIMULATED_COMMAND_QUEUED' => 'Simulated command queued',
  'SIMULATED_OBSERVATION' => 'Fictional observation recorded',
  'SYNTHETIC_SCENARIO_INPUT' => 'Fictional scenario or connection updated',
  _ => 'Demonstration activity',
};

Data _checked(Data value) {
  if (value['available'] is! bool ||
      (value['available'] == true &&
          (value['synthetic'] != true ||
              value['non_posting'] != true ||
              value['financial_implementation'] != 'NOT_STAGE5B' ||
              value['physically_confirmed_supply'] != 'UNKNOWN'))) {
    throw const ApiFailure(
      'Unexpected demonstration state. Refresh before continuing.',
      status: 503,
      code: 'DEMO_CONTRACT',
    );
  }
  return value;
}

class ControlDemoPage extends StatefulWidget {
  const ControlDemoPage({
    required this.api,
    required this.pointId,
    required this.owner,
    super.key,
  });
  final ApiClient api;
  final String pointId;
  final bool owner;
  @override
  State<ControlDemoPage> createState() => _ControlDemoPageState();
}

class _ControlDemoPageState extends State<ControlDemoPage> {
  Timer? poll;
  Data? data, pendingBody;
  String? pendingPath, error, message;
  String scenario = 'POSITIVE_CREDIT';
  bool loading = true, busy = false, enabled = false, denied = false;
  bool fetching = false;
  int loadRevision = 0;
  String get base =>
      'monitoring-points/${widget.pointId}/demonstrations/control';
  bool get local =>
      {'development', 'test'}.contains(widget.api.environment.name) &&
      widget.api.environment.controlDemoEnabled;

  @override
  void initState() {
    super.initState();
    load();
    poll = Timer.periodic(const Duration(seconds: 10), (_) {
      if (!busy && pendingBody == null && !denied && local) load(silent: true);
    });
  }

  @override
  void dispose() {
    poll?.cancel();
    super.dispose();
  }

  Future<void> load({bool silent = false}) async {
    if (busy || denied || fetching) return;
    if (!local) {
      setState(() {
        loading = false;
        enabled = false;
        data = null;
      });
      return;
    }
    fetching = true;
    final revision = ++loadRevision;
    if (!silent) {
      setState(() {
        loading = true;
        error = null;
        data = null;
      });
    }
    try {
      final capability = await widget.api.request(
        'GET',
        'demonstrations/capabilities',
      );
      final allowed =
          capability['control_demo'] == true &&
          capability['mode'] == 'SYNTHETIC_NON_POSTING' &&
          capability['physical_control'] == false &&
          capability['stage5b_posting'] == false;
      final fresh = allowed
          ? _checked(await widget.api.request('GET', base))
          : null;
      if (mounted && revision == loadRevision) {
        setState(() {
          enabled = allowed;
          data = fresh;
          error = null;
        });
      }
    } on ApiFailure catch (failure) {
      if (mounted && revision == loadRevision) {
        setState(() {
          data = null;
          error = failure.status == 409
              ? 'This demonstration changed. Refresh to review its current state.'
              : failure.message;
          if ({401, 403, 404}.contains(failure.status)) {
            denied = true;
            pendingBody = null;
            pendingPath = null;
            poll?.cancel();
          }
        });
      }
    } finally {
      fetching = false;
      if (mounted && revision == loadRevision) {
        setState(() {
          loading = false;
        });
      }
    }
  }

  Future<bool> confirm(String title, String description) async =>
      await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(title),
          content: Text(description),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(context, true),
              child: const Text('Confirm simulation'),
            ),
          ],
        ),
      ) ??
      false;

  Future<void> mutate(String path, Data body) async {
    if (!mounted || busy || denied || !local) return;
    ++loadRevision;
    setState(() {
      busy = true;
      error = null;
      message = null;
      pendingPath = path;
      pendingBody = Map<String, Object?>.unmodifiable(body);
    });
    try {
      final fresh = _checked(
        await widget.api.request('POST', path, body: body),
      );
      if (mounted) {
        setState(() {
          data = fresh;
          pendingBody = null;
          pendingPath = null;
          message = switch (fresh['outcome']) {
            'SIMULATED_RESTORE_BLOCKED' =>
              'Restoration stays blocked by zero credit or a safety lock.',
            'DEMO_POLICY_UNRESOLVED' => 'No cutoff was derived. Transfer policy is unresolved in this fixture.',
            'SIMULATED_RECEIPT_ONLY' =>
              'Simulated delivery recorded. An observation is still needed.',
            'SIMULATED_CONFIRMED' => 'Fictional observation recorded. Physical supply remains unknown.',
            _ => 'Demonstration updated.',
          };
        });
      }
    } on ApiFailure catch (failure) {
      if (mounted) {
        setState(() {
          if (failure.status == 0 || failure.status >= 500) {
            error = 'The demo action outcome is unconfirmed. Retry the same action safely.';
          } else {
            pendingBody = null;
            pendingPath = null;
            data = null;
            error = failure.status == 409
                ? 'The demo session or point changed. Refresh before continuing.'
                : failure.message;
            if ({401, 403, 404}.contains(failure.status)) {
              denied = true;
              poll?.cancel();
            }
          }
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
        });
      }
    }
  }

  Future<void> start() async {
    final previousSession = data?['session_id'];
    final selectedScenario = scenario;
    if (!await confirm(
      'Start a new demo scenario?',
      'Resets fictional credit, demo locks and demo history. Wallets and devices are unaffected.',
    )) {
      return;
    }
    if (!mounted || denied) return;
    await mutate(base, {
      'scenario': selectedScenario,
      'operation_key': newKey(),
      'expected_session_id': previousSession,
      'confirmed': true,
    });
  }

  Future<void> act(String name) async {
    if (busy || pendingBody != null || data?['available'] != true) return;
    final session = data!['session_id'];
    if (name == 'OWNER_STOP' || name == 'OWNER_RESTORE') {
      if (!await confirm(
        name == 'OWNER_STOP' ? 'Simulate Owner Stop?' : 'Simulate restoration?',
        'This changes only the fictional scenario. Zero credit and safety locks still block restoration.',
      )) {
        return;
      }
    }
    if (name == 'TENANT_TOP_UP' &&
        !await confirm(
          'Simulate an RM10 top-up?',
          'Adds fictional credit only. No payment, funding or wallet transaction is created.',
        )) {
      return;
    }
    if (!mounted || denied || data?['available'] != true) return;
    await mutate('$base/actions', {
      'session_id': session,
      'operation_key': newKey(),
      'action': name,
      if (name == 'OWNER_STOP' || name == 'OWNER_RESTORE') 'confirmed': true,
      if (name == 'TENANT_TOP_UP') 'amount_sen': 1000,
    });
  }

  List<Data> get commands =>
      (data?['commands'] as List<Object?>? ?? const <Object?>[])
          .whereType<Data>()
          .toList();
  List<Data> get history =>
      (data?['history'] as List<Object?>? ?? const <Object?>[])
          .whereType<Data>()
          .toList();
  Data? get pending {
    final rows = commands
        .where(
          (c) =>
              c['revision'] == data?['revision'] &&
              {'QUEUED', 'SENT'}.contains(c['status']),
        )
        .toList();
    return rows.isEmpty ? null : rows.last;
  }

  bool get active => enabled && data?['available'] == true;
  bool get canAct => active && !busy && pendingBody == null && error == null;
  Widget button(String label, String name, {bool allowed = true}) =>
      OutlinedButton(
        onPressed: canAct && allowed ? () => act(name) : null,
        child: Text(label),
      );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Supply demo · simulated'),
      actions: [
        IconButton(
          onPressed: busy || pendingBody != null || denied
              ? null
              : () => load(),
          tooltip: 'Refresh demonstration',
          icon: const Icon(Icons.refresh),
        ),
      ],
    ),
    body: Column(
      children: [
        const Padding(
          padding: EdgeInsets.all(12),
          child: Notice(
            'DEMO — FICTIONAL CREDIT / SIMULATED SUPPLY. No wallet postings or physical device commands.',
          ),
        ),
        Expanded(
          child: ProductBody(
            children: [
              if (loading)
                const SizedBox(height: 160, child: LoadingView())
              else if (!enabled)
                SizedBox(
                  height: 220,
                  child: error != null
                      ? ErrorView(
                          message: error!,
                          onRetry: denied ? null : () => load(),
                        )
                      : const EmptyView(
                          title: 'Local demo unavailable',
                          message: 'This session has no active supply demonstration.',
                        ),
                )
              else ...[
                if (error != null)
                  SizedBox(
                    height: 220,
                    child: ErrorView(
                      message: error!,
                      onRetry: denied
                          ? null
                          : pendingBody != null
                          ? () => mutate(pendingPath!, pendingBody!)
                          : () => load(),
                    ),
                  ),
                if (busy) const LinearProgressIndicator(),
                if (message != null) ...[
                  Notice(message!),
                  const SizedBox(height: 16),
                ],
                if (pendingBody != null && !busy)
                  const Notice(
                    'Retry resubmits the same demo action. If you reload, review the current demo state before another top-up.',
                  ),
                if (!loading && error == null && widget.owner)
                  SectionCard(
                    title: active
                        ? 'Start another scenario'
                        : 'Start a demonstration',
                    subtitle: 'Scenario credit, locks and device observations are fictional and reset with the local session.',
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        DropdownButtonFormField<String>(
                          initialValue: scenario,
                          isExpanded: true,
                          decoration: const InputDecoration(
                            labelText: 'New demo scenario',
                          ),
                          items: demoScenarios.entries
                              .map(
                                (e) => DropdownMenuItem(
                                  value: e.key,
                                  child: Text(
                                    e.value,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                              )
                              .toList(),
                          onChanged: busy || pendingBody != null
                              ? null
                              : (value) => setState(() {
                                  scenario = value!;
                                }),
                        ),
                        const SizedBox(height: 12),
                        FilledButton(
                          onPressed: busy || pendingBody != null ? null : start,
                          child: const Text('Start selected scenario'),
                        ),
                      ],
                    ),
                  ),
                if (data?['available'] == false && !widget.owner)
                  const SizedBox(
                    height: 180,
                    child: EmptyView(
                      title: 'No demo started',
                      message: 'Your Owner can start a fictional scenario for this point.',
                    ),
                  ),
                if (active && error == null) ...[
                  const SizedBox(height: 24),
                  PageHeading(
                    'Fictional point scenario',
                    demoScenarios[data!['scenario']] ?? 'Synthetic scenario',
                  ),
                  ResponsiveGrid(
                    children: [
                      MetricTile(
                        'Fictional credit',
                        _money(data!['fixture_available_sen']),
                        'Separate from Personal and Home Wallet balances',
                        icon: Icons.science_outlined,
                      ),
                      MetricTile(
                        'Desired demo supply',
                        _supply(data!['desired']),
                        'An intention, not confirmation',
                        icon: Icons.power_settings_new,
                      ),
                      MetricTile(
                        'Simulated observation',
                        _supply(data!['simulated_confirmed_supply']),
                        'Fictional actuator feedback only',
                        icon: Icons.fact_check_outlined,
                      ),
                      const MetricTile(
                        'Physical supply',
                        'Unknown',
                        'No physical feedback or switching',
                        icon: Icons.electrical_services_outlined,
                      ),
                    ],
                  ),
                  const SizedBox(height: 24),
                  SectionCard(
                    title: 'Credit and locks',
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Owner Stop: ${data!['owner_stop'] == true ? 'Active' : 'Clear'}',
                        ),
                        Text(
                          'Safety lock: ${data!['safety_lock'] == true ? 'Active' : 'Clear'}',
                        ),
                        Text(
                          'Prepaid demonstration: ${data!['prepaid_enabled'] == true ? 'Enabled' : 'Monitoring only · no automatic zero-credit cutoff'}',
                        ),
                        const Text(
                          'Credit percentage: Not calculated in this demo.',
                        ),
                        const Text(
                          'Observed-cost previews stay separate from fictional credit.',
                        ),
                        const SizedBox(height: 12),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            if (widget.owner) ...[
                              button('Simulate Owner Stop', 'OWNER_STOP'),
                              button('Simulate restoration', 'OWNER_RESTORE'),
                            ] else
                              button(
                                'Simulate RM10 top-up',
                                'TENANT_TOP_UP',
                                allowed: data!['prepaid_enabled'] == true,
                              ),
                            OutlinedButton(
                              onPressed: canAct
                                  ? () => Navigator.push(
                                      context,
                                      MaterialPageRoute<void>(
                                        builder: (_) => PricingPage(
                                          api: widget.api,
                                          pointId: widget.pointId,
                                          owner: widget.owner,
                                        ),
                                      ),
                                    )
                                  : null,
                              child: const Text('Open observed-cost preview'),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),
                  SectionCard(
                    title: 'Simulated command lifecycle',
                    subtitle:
                        'Demo device: ${data!['online'] == true ? 'Connected' : 'Offline'}. Offline never means supply is off.',
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Commands expire after 30 seconds in this scenario. Delivery alone never confirms supply.',
                        ),
                        if (widget.owner)
                          Wrap(
                            spacing: 8,
                            runSpacing: 8,
                            children: [
                              button(
                                data!['online'] == true
                                    ? 'Simulate offline'
                                    : 'Simulate connection',
                                data!['online'] == true
                                    ? 'SIMULATE_DISCONNECT'
                                    : 'SIMULATE_CONNECT',
                              ),
                              button(
                                'Queue simulated command',
                                'QUEUE_COMMAND',
                                allowed: data!['desired'] != 'UNKNOWN',
                              ),
                              button(
                                'Simulate delivery',
                                'DELIVER_COMMAND',
                                allowed: pending != null,
                              ),
                              button(
                                'Confirm simulated observation',
                                'ACK_COMMAND',
                                allowed: pending?['status'] == 'SENT',
                              ),
                              button(
                                'Advance demo past expiry',
                                'EXPIRE_COMMAND',
                                allowed: pending != null,
                              ),
                            ],
                          ),
                        for (final command in commands.reversed)
                          ListTile(
                            contentPadding: EdgeInsets.zero,
                            title: Text(
                              '${_supply(command['desired'])} · ${_commandLabel(command['status'])}',
                            ),
                            subtitle: Text(
                              'Demo revision ${command['revision']} · attempts ${command['attempts']}',
                            ),
                          ),
                        if (commands.isEmpty)
                          const Padding(
                            padding: EdgeInsets.only(top: 12),
                            child: Text('No simulated commands queued.'),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),
                  SectionCard(
                    title: 'Fictional activity',
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (final row in history.reversed.take(20))
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: Text(
                              '${_activityLabel(row['kind'])} · demo revision ${row['revision']}',
                            ),
                          ),
                        const Text(
                          'Demo history resets with the local session. Wallet transactions and saved notifications stay separate.',
                        ),
                      ],
                    ),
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
