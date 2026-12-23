import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../auth/account_gateway.dart';
import '../auth/account_settings.dart';
import '../auth/identity_gateway.dart';
import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../design/theme.dart';
import '../management/management.dart'
    show Data, JoinPage, confirm, failure, perform;
import '../notifications/push_client.dart';
import '../pricing/pricing.dart';
import '../alerts/alerts.dart';
import '../reports/reports.dart';
import '../wallets/wallets.dart';
import 'support_page.dart';

Future<T?> openV2<T>(BuildContext context, Widget page) async {
  final parent = context.findAncestorStateOfType<_V2PageState>();
  parent?.coveredByPage = true;
  try {
    return await Navigator.of(context).push<T>(
      PageRouteBuilder<T>(
        pageBuilder: (_, _, _) => page,
        transitionDuration: Duration.zero,
        reverseTransitionDuration: Duration.zero,
      ),
    );
  } finally {
    parent?.coveredByPage = false;
  }
}

Future<void> openHomeTransfer(
  BuildContext context,
  ApiClient api,
  Data home,
  VoidCallback refresh,
) async {
  final personal = await perform(
    context,
    () => api.request('GET', 'wallets/personal'),
  );
  if (personal == null || !context.mounted) return;
  await openV2<void>(
    context,
    WalletOperationPage(
      api: api,
      walletId: personal['id'] as String,
      kind: 'transfer',
      homes: [home],
      consumer: true,
      availableSen: personal['available_sen'] as int,
    ),
  );
  refresh();
}

String modeLabel(Data p) => p['billing_mode'] == 'PREPAID'
    ? 'Rental · Prepaid'
    : p['usage'] == 'SELF_USE'
    ? 'Self-use · Monitoring Only'
    : 'Rental · Monitoring Only';

bool payableBill(Data bill) =>
    bill['status'] == 'CLOSED' && (bill['outstanding_sen'] as int) > 0;
int outstandingTotal(Iterable<Data> bills) => bills
    .where(payableBill)
    .fold(0, (sum, bill) => sum + (bill['outstanding_sen'] as int));

Future<Data> propertyOverview(
  ApiClient api,
  Data p, {
  required bool owner,
  bool includeAnalysis = true,
}) async {
  final id = p['id'] as String;
  final point = await api.request('GET', 'properties/$id/point');
  final base = "monitoring-points/${point['id']}";
  final live = await api.request('GET', '$base/live');
  final preview = await api.request('GET', '$base/billing/preview');
  Data? analysis;
  if (includeAnalysis &&
      api.environment.analysisEnabled &&
      point['active_binding_id'] != null) {
    try {
      analysis = await api.request('GET', '$base/analysis');
    } on ApiFailure catch (error) {
      // Optional analysis should not block a usable property overview on a
      // temporary network or server failure. Access denials still propagate.
      if (error.status != 0 && error.status < 500) rethrow;
    }
  }
  final alerts = !api.environment.simulationEnabled
      ? <Data>[]
      : await api.records('$base/alerts');
  final wallets =
      p['billing_mode'] == 'PREPAID' && api.environment.simulationEnabled
      ? (await api.records('wallets/home'))
            .where((w) => w['property_id'] == id)
            .toList()
      : <Data>[];
  final bills = wallets.isEmpty
      ? <Data>[]
      : await api.records('properties/$id/bills');
  final outstanding = outstandingTotal(bills);
  final attention = <String>[];
  final name = p['name'];
  if (point['active_binding_id'] == null) {
    attention.add('$name: No Meter Connected');
  } else if (live['freshness'] != 'FRESH' || live['quality'] != 'ACCEPTED') {
    attention.add('$name: Meter data unavailable or stale');
  }
  if (alerts.isNotEmpty) {
    attention.add('$name: Recorded alerts need review in Electricity Usage');
  }
  if (wallets.length == 1 && (wallets.single['available_sen'] as int) <= 1500) {
    attention.add('$name: Low shared Home Wallet credit');
  }
  if (outstanding > 0) attention.add('$name: Outstanding electricity bill');
  return {
    'analysis': analysis,
    'point': point,
    'live': live,
    'preview': preview,
    'alerts': alerts,
    'wallet': wallets.length == 1 ? wallets.single : null,
    'bills': bills,
    'outstanding_sen': outstanding,
    'attention': attention,
    'description':
        "${point['active_binding_id'] == null ? 'No Meter Connected' : statusLabel(live['freshness'])} · ${preview['observed_kwh'] == null ? 'Usage unknown' : '${displayQuantity(preview['observed_kwh'], 'kWh')} this month'}${wallets.length == 1 ? " · ${money(wallets.single['available_sen'] as int)} available" : ''}",
  };
}

String analysisStatus(Data? data) {
  if (data == null) return 'Usage analysis unavailable';
  if ((data['anomalies'] as List? ?? []).isNotEmpty) {
    return 'Unusual usage detected';
  }
  final days = (data['dataset'] as Map?)?['consecutive_days_through_yesterday'];
  return days is int && days >= 15
      ? 'No unusual usage detected in the analysed history'
      : 'More usage history is needed';
}

Future<Data> archiveProperty(ApiClient api, String id, int version) async {
  try {
    return await api.request(
      'POST',
      'properties/$id/remove',
      body: {'expected_version': version},
    );
  } on ApiFailure catch (error) {
    if (error.status != 0 && error.status < 500) rethrow;
    // The commit may have succeeded even when its response was lost. The
    // archived collection can confirm it without fetching a revoked detail.
    final archived = await api.records('properties/archived');
    for (final property in archived) {
      if (property['id'] == id) return property;
    }
    // The endpoint is idempotent for an already archived property and checks
    // the original version if it is still active.
    return api.request(
      'POST',
      'properties/$id/remove',
      body: {'expected_version': version},
    );
  }
}

/// Shared existing loading/error/body components; never show retained data after
/// a denied refresh. Poll beneath dialogs too so revocation clears protected routes.
class V2Page extends StatefulWidget {
  const V2Page({
    required this.title,
    required this.load,
    required this.content,
    this.resolved,
    this.dataTitle,
    super.key,
  });
  final String title;
  final String Function(Data)? dataTitle;
  final Future<Data> Function() load;
  final Widget? Function(BuildContext, Data)? resolved;
  final List<Widget> Function(BuildContext, Data, VoidCallback) content;
  @override
  State<V2Page> createState() => _V2PageState();
}

class _V2PageState extends State<V2Page> {
  late Future<Data> pending;
  Timer? timer;
  bool loading = false;
  bool refreshRequested = false;
  bool pollingPaused = false;
  bool coveredByPage = false;

  Future<Data> load() {
    loading = true;
    return Future.sync(widget.load).whenComplete(() {
      loading = false;
      if (refreshRequested) {
        refreshRequested = false;
        scheduleMicrotask(refresh);
      }
    });
  }

  @override
  void initState() {
    super.initState();
    pending = load();
    pending.ignore();
    timer = Timer.periodic(const Duration(seconds: 15), (_) {
      if (mounted && !loading && !pollingPaused && !coveredByPage) {
        refresh();
      }
    });
  }

  void refresh() {
    if (!mounted || pollingPaused) return;
    if (loading) {
      refreshRequested = true;
    } else {
      final next = load();
      next.ignore(); // Revocation may dispose this page before FutureBuilder subscribes.
      setState(() {
        pending = next;
      });
    }
  }

  @override
  void dispose() {
    timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: FutureBuilder<Data>(
        future: pending,
        builder: (context, snapshot) => Text(
          snapshot.hasData && widget.dataTitle != null
              ? widget.dataTitle!(snapshot.data!)
              : widget.title,
          style: widget.title == 'Home'
              ? const TextStyle(fontSize: 28, fontWeight: FontWeight.w900)
              : null,
        ),
      ),
      actions: [
        IconButton(
          onPressed: refresh,
          tooltip: 'Refresh',
          icon: const Icon(Icons.refresh),
        ),
      ],
    ),
    body: FutureBuilder<Data>(
      future: pending,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done &&
            !snapshot.hasData) {
          return const LoadingView();
        }
        if (snapshot.hasError) {
          return ErrorView(message: failure(snapshot.error), onRetry: refresh);
        }
        final resolved = widget.resolved?.call(context, snapshot.data!);
        return resolved ??
            ProductBody(
              children: widget.content(context, snapshot.data!, refresh),
            );
      },
    ),
  );
}

class V2Properties extends StatelessWidget {
  const V2Properties({required this.api, this.home = false, super.key});
  final ApiClient api;
  final bool home;
  @override
  Widget build(BuildContext context) => V2Page(
    title: home ? 'Home' : 'Properties',
    load: () async => {'items': await api.records('properties')},
    content: (context, data, refresh) {
      final items = (data['items'] as List).cast<Data>();
      Future<void> openProperty(Data p) async {
        await openV2<void>(
          context,
          V2PropertyDetail(
            api: api,
            propertyId: p['id'] as String,
            owner: true,
          ),
        );
        refresh();
      }

      return [
        Align(
          alignment: Alignment.centerLeft,
          child: FilledButton.icon(
            onPressed: () async {
              final prop = await openV2<Data>(context, PropertyForm(api: api));
              if (prop != null && context.mounted) {
                await openV2<void>(
                  context,
                  V2PropertyDetail(
                    api: api,
                    propertyId: prop['id'] as String,
                    owner: true,
                  ),
                );
                refresh();
              }
            },
            icon: const Icon(Icons.add),
            label: const Text('Add Property'),
          ),
        ),
        if (!home)
          ListTile(
            leading: const Icon(Icons.archive_outlined),
            title: const Text('Archived Properties'),
            subtitle: const Text('View retained balances and billing history'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openV2<void>(context, V2ArchivedProperties(api: api)),
          ),
        const SizedBox(height: 20),
        if (items.isEmpty)
          const SizedBox(
            height: 220,
            child: EmptyView(
              title: 'Add your first Property',
              message: 'Start with a name and how you use the property. Connect a meter and configure pricing when ready.',
            ),
          ),
        for (final p in items)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Semantics(
              container: true,
              button: true,
              label: "Open ${p['name']}",
              excludeSemantics: true,
              onTap: () => openProperty(p),
              child: InkWell(
                onTap: () => openProperty(p),
                child: SectionCard(
                  title: p['name'] as String? ?? 'Property',
                  child: ListTile(
                    title: Text(
                      p['schema_version'] == 2
                          ? modeLabel(p)
                          : 'Existing property · review required',
                    ),
                    subtitle: Text(p['address'] as String? ?? ''),
                    trailing: const Icon(Icons.chevron_right),
                  ),
                ),
              ),
            ),
          ),
      ];
    },
  );
}

class V2ArchivedProperties extends StatelessWidget {
  const V2ArchivedProperties({required this.api, super.key});
  final ApiClient api;

  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Archived Properties',
    load: () async => {'items': await api.records('properties/archived')},
    content: (context, data, refresh) => [
      const Notice(
        'Archived properties retain their Home Wallet balance and billing history. Any refund is arranged directly by the Owner.',
      ),
      if ((data['items'] as List).isEmpty)
        const SizedBox(
          height: 220,
          child: EmptyView(
            title: 'No archived properties',
            message: 'Properties you archive will appear here.',
          ),
        ),
      for (final p in (data['items'] as List).cast<Data>())
        SectionCard(
          title: p['name'] as String,
          icon: Icons.archive_outlined,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Archived ${formatMyt(p['removed_at'])}'),
              if (p['retained_balance_sen'] is int)
                MetricTile(
                  'Retained Home Wallet balance',
                  money(p['retained_balance_sen'] as int),
                  'Archived balance',
                  icon: Icons.account_balance_wallet_outlined,
                  highlight: true,
                ),
              if (p['home_wallet_id'] != null)
                ListTile(
                  title: const Text('Transaction history'),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => openV2<void>(
                    context,
                    WalletHistoryPage(
                      api: api,
                      walletId: p['home_wallet_id'] as String,
                      consumer: true,
                    ),
                  ),
                ),
              if (api.environment.simulationEnabled &&
                  (p['billing_mode'] == 'PREPAID' ||
                      p['home_wallet_id'] != null))
                ListTile(
                  title: const Text('Electricity bills'),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => openV2<void>(
                    context,
                    V2Bills(
                      api: api,
                      propertyId: p['id'] as String,
                      owner: true,
                      archived: true,
                    ),
                  ),
                ),
            ],
          ),
        ),
    ],
  );
}

class PropertyForm extends StatefulWidget {
  const PropertyForm({required this.api, this.property, super.key});
  final ApiClient api;
  final Data? property;
  @override
  State<PropertyForm> createState() => _PropertyFormState();
}

class _PropertyFormState extends State<PropertyForm> {
  final form = GlobalKey<FormState>();
  final name = TextEditingController(), address = TextEditingController();
  final requestKey = newKey();
  String usage = 'RENTAL', billing = 'MONITORING_ONLY';
  bool busy = false;
  String? error;
  @override
  void initState() {
    super.initState();
    final p = widget.property;
    if (p != null) {
      name.text = p['name'] as String? ?? '';
      address.text = p['address'] as String? ?? '';
      usage = p['usage'] as String? ?? usage;
      billing = p['billing_mode'] as String? ?? billing;
    }
  }

  @override
  void dispose() {
    name.dispose();
    address.dispose();
    super.dispose();
  }

  Future<void> save() async {
    if (busy || !form.currentState!.validate()) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final result = await widget.api.request(
        widget.property == null ? 'POST' : 'PATCH',
        widget.property == null
            ? 'properties'
            : 'properties/${widget.property!['id']}',
        body: {
          'name': name.text.trim(),
          'address': address.text.trim(),
          'usage': usage,
          'billing_mode': usage == 'SELF_USE' ? 'MONITORING_ONLY' : billing,
          if (widget.property == null)
            'idempotency_key': requestKey
          else
            'expected_version': widget.property!['version'],
        },
      );
      if (mounted) Navigator.pop(context, result);
    } on Exception catch (e) {
      if (mounted) setState(() => error = failure(e));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Text(widget.property == null ? 'Add Property' : 'Edit Property'),
    ),
    body: ProductBody(
      children: [
        Form(
          key: form,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              TextFormField(
                controller: name,
                enabled: !busy,
                maxLength: 120,
                decoration: const InputDecoration(labelText: 'Property name'),
                validator: (s) => s == null || s.trim().isEmpty
                    ? 'Enter a property name.'
                    : null,
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: address,
                enabled: !busy,
                maxLength: 500,
                decoration: const InputDecoration(
                  labelText: 'Address (optional)',
                ),
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                initialValue: usage,
                decoration: const InputDecoration(labelText: 'Property Usage'),
                items: const [
                  DropdownMenuItem(value: 'SELF_USE', child: Text('Self-use')),
                  DropdownMenuItem(value: 'RENTAL', child: Text('Rental')),
                ],
                onChanged: busy
                    ? null
                    : (v) => setState(() {
                        usage = v!;
                        if (usage == 'SELF_USE') billing = 'MONITORING_ONLY';
                      }),
              ),
              if (usage == 'RENTAL') ...[
                const SizedBox(height: 16),
                DropdownButtonFormField<String>(
                  initialValue: billing,
                  decoration: const InputDecoration(labelText: 'Billing Mode'),
                  items: const [
                    DropdownMenuItem(
                      value: 'MONITORING_ONLY',
                      child: Text('Monitoring Only'),
                    ),
                    DropdownMenuItem(value: 'PREPAID', child: Text('Prepaid')),
                  ],
                  onChanged: busy ? null : (v) => setState(() => billing = v!),
                ),
              ],
              const SizedBox(height: 20),
              if (error != null)
                Text(
                  error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              FilledButton(
                onPressed: busy ? null : save,
                child: Text(busy ? 'Saving…' : 'Save Property'),
              ),
            ],
          ),
        ),
      ],
    ),
  );
}

class TenantProperty extends StatelessWidget {
  const TenantProperty({required this.api, this.usage = false, super.key});
  final ApiClient api;
  final bool usage;
  @override
  Widget build(BuildContext context) => V2Page(
    title: usage ? 'Property' : 'Home',
    load: () async => {
      'items': await api.records('properties'),
      'requests': await api.records('join-requests'),
    },
    content: (context, data, refresh) {
      final items = (data['items'] as List).cast<Data>();
      return [
        if (usage || items.isEmpty)
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.icon(
              onPressed: () async {
                await openV2<void>(context, JoinPage(api: api, consumer: true));
                refresh();
              },
              icon: const Icon(Icons.add),
              label: const Text('Add Property'),
            ),
          ),
        if ((data['requests'] as List).any((r) => r['status'] == 'PENDING'))
          const Notice('Waiting for Approval'),
        if (items.isEmpty)
          const SizedBox(
            height: 220,
            child: EmptyView(
              title: 'No properties yet',
              message: 'Enter a Join Code from your Owner to add a property.',
            ),
          ),
        for (final p in items)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: SectionCard(
              title: p['name'] as String? ?? 'Property',
              child: ListTile(
                title: Text(
                  p['schema_version'] == 2
                      ? modeLabel(p)
                      : 'Existing property · review required',
                ),
                trailing: const Icon(Icons.chevron_right),
                onTap: () async {
                  await openV2<void>(
                    context,
                    V2PropertyDetail(
                      api: api,
                      propertyId: p['id'] as String,
                      owner: false,
                    ),
                  );
                  refresh();
                },
              ),
            ),
          ),
      ];
    },
  );
}

class V2PropertyDetail extends StatelessWidget {
  const V2PropertyDetail({
    required this.api,
    required this.propertyId,
    required this.owner,
    super.key,
  });
  final ApiClient api;
  final String propertyId;
  final bool owner;
  Future<Data> load() async {
    final property = await api.request('GET', 'properties/$propertyId');
    if (property['schema_version'] != 2) {
      return {'property': property, 'legacy': true};
    }
    return {
      'property': property,
      ...await propertyOverview(api, property, owner: owner),
    };
  }

  @override
  Widget build(BuildContext context) => V2Page(
    title: '',
    dataTitle: (data) => (data['property'] as Data)['name'] as String,
    load: load,
    content: (context, data, refresh) {
      final p = data['property'] as Data;
      if (data['legacy'] == true) {
        return [
          PageHeading(p['name'] as String, 'Existing history is retained.'),
          const Notice(
            'This property needs a scope and financial review before V2 changes. Nothing has been migrated or removed.',
          ),
        ];
      }
      final point = data['point'] as Data,
          live = data['live'] as Data,
          preview = data['preview'] as Data;
      final latest = live['latest'] as Map?;
      return [
        Text(modeLabel(p)),
        ResponsiveGrid(
          children: [
            MetricTile(
              'Current power',
              live['freshness'] == 'FRESH' &&
                      live['quality'] == 'ACCEPTED' &&
                      latest != null
                  ? displayQuantity(latest['power_w'], 'W', decimals: 0)
                  : 'Unknown',
              statusLabel(live['freshness']),
              icon: Icons.bolt_outlined,
            ),
            MetricTile(
              'Electricity this month',
              displayQuantity(preview['observed_kwh'], 'kWh'),
              'Recorded readings',
              icon: Icons.bar_chart_outlined,
            ),
            MetricTile(
              'Estimated monthly cost',
              preview['rounded_preview_sen'] == null
                  ? 'Unavailable'
                  : money(preview['rounded_preview_sen'] as int),
              'Based on eligible recorded usage',
              icon: Icons.receipt_long_outlined,
            ),
          ],
        ),
        const SizedBox(height: 20),
        if (point['active_binding_id'] == null)
          const Notice('No Meter Connected'),
        if (point['active_binding_id'] != null && live['simulation'] == true)
          const Notice(
            'Simulated Virtual Meter readings · not physical measurements',
          ),
        if (live['provenance'] == 'PZEM_PILOT' &&
            live['data_origin'] != 'SYNTHETIC_TEST')
          const Notice(
            'Unverified meter data · not accepted for Demo billing or physical control',
          ),
        Text(analysisStatus(data['analysis'] as Data?)),
        ListTile(
          leading: const Icon(Icons.bolt_outlined),
          title: const Text('Electricity Usage'),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => openV2<void>(
            context,
            ReportsPage(
              api: api,
              pointId: point['id'] as String,
              consumer: true,
            ),
          ),
        ),
        if (api.environment.simulationEnabled)
          ListTile(
            title: Text(owner ? 'Usage Alerts and Rules' : 'Usage Alerts'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openV2<void>(
              context,
              AlertsPage(
                api: api,
                pointId: point['id'] as String,
                owner: owner,
                consumer: true,
              ),
            ),
          ),
        if (owner && p['usage'] == 'RENTAL')
          ListTile(
            leading: const Icon(Icons.people_outline),
            title: const Text('Join Code'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openV2<void>(
              context,
              V2Tenants(api: api, propertyId: propertyId),
            ),
          ),
        if (p['billing_mode'] == 'PREPAID' &&
            api.environment.simulationEnabled) ...[
          ListTile(
            leading: const Icon(Icons.power_settings_new_outlined),
            title: const Text('Electricity Supply'),
            subtitle: const Text('Simulated control · physical state unknown'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openV2<void>(
              context,
              V2Supply(api: api, propertyId: propertyId, owner: owner),
            ),
          ),
        ],
        if (owner)
          ListTile(
            leading: const Icon(Icons.settings_outlined),
            title: const Text('Property Settings'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () async {
              final removed = await openV2<bool>(
                context,
                V2PropertySettings(api: api, property: p, point: point),
              );
              if (removed == true && context.mounted) {
                Navigator.pop(context);
              } else {
                refresh();
              }
            },
          ),
      ];
    },
  );
}

class V2PropertySettings extends StatelessWidget {
  const V2PropertySettings({
    required this.api,
    required this.property,
    required this.point,
    super.key,
  });
  final ApiClient api;
  final Data property, point;
  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Property Settings',
    load: () async => api.request('GET', "properties/${property['id']}"),
    content: (context, p, refresh) => [
      PageHeading(
        p['name'] as String,
        'Changes are checked against current tenants, funds and meter state.',
      ),
      ListTile(
        title: const Text('Edit Property'),
        trailing: const Icon(Icons.chevron_right),
        onTap: () async {
          await openV2<Data>(context, PropertyForm(api: api, property: p));
          refresh();
        },
      ),
      ListTile(
        title: const Text('Pricing'),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => openV2<void>(
          context,
          PricingPage(api: api, pointId: point['id'] as String, owner: true),
        ),
      ),
      ListTile(
        title: const Text('Meter Connection'),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => openV2<void>(
          context,
          V2Meter(api: api, propertyId: p['id'] as String),
        ),
      ),
      ListTile(
        leading: const Icon(Icons.archive_outlined),
        title: const Text('Archive Property'),
        onTap: () async {
          final review = await perform(
            context,
            () => api.request('GET', "properties/${p['id']}/deletion-status"),
          );
          if (review == null || !context.mounted) return;
          if (review['can_delete'] != true) {
            await showDialog<void>(
              context: context,
              useRootNavigator: false,
              builder: (c) => AlertDialog(
                title: const Text('Resolve dependencies first'),
                content: const Text(
                  'Remove active tenants, disconnect the meter, settle outstanding bills and resolve pending requests. Any remaining Home Wallet credit may be retained.',
                ),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(c),
                    child: const Text('Close'),
                  ),
                ],
              ),
            );
            return;
          }
          final accepted = await confirm(
            context,
            'Archive "${p['name']}"?',
            'The Property will move to Archived Properties. Its Home Wallet balance, bills and transaction history will be preserved. Any refund is arranged directly by you.',
          );
          if (accepted == null || !context.mounted) return;
          final page = context.findAncestorStateOfType<_V2PageState>();
          if (page != null) {
            page.pollingPaused = true;
            // Finish an already-started detail request before removing its scope.
            try {
              await page.pending;
            } on Exception {
              // The existing page error handler owns this result.
            }
          }
          if (!context.mounted) return;
          final removed = await perform(
            context,
            () => archiveProperty(
              api,
              p['id'] as String,
              review['property_version'] as int,
            ),
          );
          if (removed != null && context.mounted) {
            Navigator.pop(context, true);
          } else if (page != null) {
            page.pollingPaused = false;
          }
        },
      ),
    ],
  );
}

class V2Meter extends StatelessWidget {
  const V2Meter({required this.api, required this.propertyId, super.key});
  final ApiClient api;
  final String propertyId;
  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Meter Connection',
    load: () => api.request('GET', 'properties/$propertyId/point'),
    content: (context, point, refresh) => [
      Text(
        point['active_binding_id'] == null
            ? 'No Meter Connected'
            : 'Meter assigned · connectivity requires a valid update',
      ),
      const Notice(
        'Only a securely provisioned meter belonging to this Owner can be connected. A Meter ID alone does not establish ownership.',
      ),
      FilledButton(
        onPressed: () async {
          final controller = TextEditingController();
          final device = await showDialog<String>(
            context: context,
            useRootNavigator: false,
            builder: (c) => AlertDialog(
              title: Text(
                point['active_binding_id'] == null
                    ? 'Connect Meter'
                    : 'Replace Meter',
              ),
              content: TextField(
                controller: controller,
                decoration: const InputDecoration(labelText: 'Meter ID'),
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(c),
                  child: const Text('Cancel'),
                ),
                FilledButton(
                  onPressed: () => Navigator.pop(c, controller.text.trim()),
                  child: const Text('Connect'),
                ),
              ],
            ),
          );
          if (device != null && context.mounted) {
            await perform(
              context,
              () => api.request(
                'POST',
                "monitoring-points/${point['id']}/device-bindings",
                body: {
                  'device_id': device,
                  'expected_version': point['version'],
                },
              ),
            );
            refresh();
          }
        },
        child: Text(
          point['active_binding_id'] == null
              ? 'Connect Meter'
              : 'Replace Meter',
        ),
      ),
      if (point['active_binding_id'] != null)
        OutlinedButton(
          onPressed: () async {
            if (await confirm(
                      context,
                      'Disconnect Meter?',
                      'Readings and binding history will be retained.',
                    ) !=
                    null &&
                context.mounted) {
              await perform(
                context,
                () => api.request(
                  'POST',
                  "monitoring-points/${point['id']}/device-bindings/end",
                  body: {'expected_version': point['version']},
                ),
              );
              refresh();
            }
          },
          child: const Text('Disconnect Meter'),
        ),
    ],
  );
}

class V2Tenants extends StatefulWidget {
  const V2Tenants({required this.api, required this.propertyId, super.key});
  final ApiClient api;
  final String propertyId;
  @override
  State<V2Tenants> createState() => _V2TenantsState();
}

class _V2TenantsState extends State<V2Tenants> {
  String? code;

  ButtonStyle actionStyle({required bool positive}) =>
      ElevatedButton.styleFrom(
        backgroundColor: positive ? EaZyColors.success : EaZyColors.dangerSoft,
        foregroundColor: positive ? Colors.white : EaZyColors.danger,
        shadowColor: EaZyColors.ink.withValues(alpha: 0.28),
        elevation: 1,
        minimumSize: const Size(48, 44),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(11)),
        textStyle: const TextStyle(fontWeight: FontWeight.w700),
      ).copyWith(
        elevation: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.disabled)) return 0;
          if (states.contains(WidgetState.hovered) ||
              states.contains(WidgetState.focused)) {
            return 5;
          }
          return states.contains(WidgetState.pressed) ? 2 : 1;
        }),
      );

  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Join Code',
    load: () async => {
      'tenants': await widget.api.records(
        'properties/${widget.propertyId}/tenant-summary',
      ),
      'requests': await widget.api.records(
        'properties/${widget.propertyId}/join-requests',
      ),
    },
    content: (context, data, refresh) => [
      SectionCard(
        title: 'Join Code',
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'A code allows a Tenant to request access. Owner approval is still required. New codes expire after 24 hours.',
            ),
            if (code != null) SelectableText(code!),
            Wrap(
              spacing: 12,
              children: [
                OutlinedButton(
                  onPressed: () async {
                    final result = await perform(
                      context,
                      () => widget.api.request(
                        'POST',
                        'properties/${widget.propertyId}/join-codes',
                        body: {},
                      ),
                    );
                    if (result != null && mounted) {
                      setState(() => code = result['code'] as String);
                    }
                  },
                  child: const Text('Create Join Code'),
                ),
                if (code != null)
                  TextButton(
                    onPressed: () =>
                        Clipboard.setData(ClipboardData(text: code!)),
                    child: const Text('Copy Code'),
                  ),
              ],
            ),
          ],
        ),
      ),
      const SizedBox(height: 20),
      const Text('Requests'),
      for (final request in data['requests'] as List)
        if (request['status'] == 'PENDING')
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: const Text('Tenant access request'),
                      subtitle: Text('User ID: ${request['tenant_uid']}'),
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      alignment: WrapAlignment.end,
                      spacing: 10,
                      runSpacing: 8,
                      children: [
                        ElevatedButton(
                          style: actionStyle(positive: true),
                          onPressed: () async {
                            await perform(
                              context,
                              () => widget.api.request(
                                'POST',
                                "join-requests/${request['id']}/approve",
                                body: {},
                              ),
                            );
                            refresh();
                          },
                          child: const Text('Approve'),
                        ),
                        ElevatedButton(
                          style: actionStyle(positive: false),
                          onPressed: () async {
                            await perform(
                              context,
                              () => widget.api.request(
                                'POST',
                                "join-requests/${request['id']}/reject",
                                body: {},
                              ),
                            );
                            refresh();
                          },
                          child: const Text('Reject'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
      const Divider(),
      const Text('Approved Tenants'),
      for (final tenant in data['tenants'] as List)
        ListTile(
          title: Text(tenant['username'] as String? ?? 'Name unavailable'),
          subtitle: Text(
            "User ID: ${tenant['tenant_uid']}\nJoined ${formatMyt(tenant['created_at'])} · ${tenant['status']}",
          ),
          trailing: tenant['status'] == 'ACTIVE'
              ? ElevatedButton(
                  style: actionStyle(positive: false),
                  onPressed: () async {
                    if (await confirm(
                              context,
                              'Remove Tenant?',
                              'Property access ends immediately. Shared credit is retained; no automatic refund or checkout bill is created.',
                            ) !=
                            null &&
                        context.mounted) {
                      await perform(
                        context,
                        () => widget.api.request(
                          'POST',
                          "tenancies/${tenant['id']}/end",
                          body: {
                            'expected_version': tenant['version'],
                            'reason': 'Owner removed Tenant',
                          },
                        ),
                      );
                      refresh();
                    }
                  },
                  child: const Text('Remove'),
                )
              : null,
        ),
    ],
  );
}

class V2WalletDirectory extends StatelessWidget {
  const V2WalletDirectory({required this.api, required this.owner, super.key});
  final ApiClient api;
  final bool owner;
  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Wallet',
    load: () async => {'items': await api.records('properties')},
    content: (context, data, refresh) => [
      if (!api.environment.simulationEnabled)
        const Notice('Wallet is unavailable in Staging.')
      else ...[
        if (!owner)
          Card(
            child: ListTile(
              leading: const Icon(Icons.account_balance_wallet_outlined),
              title: const Text('Personal Wallet'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () =>
                  openV2<void>(context, V2Wallet(api: api, owner: false)),
            ),
          ),
        const SizedBox(height: 16),
        for (final p in (data['items'] as List).cast<Data>())
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: SectionCard(
              title: p['name'] as String,
              child: ListTile(
                leading: const Icon(Icons.home_outlined),
                title: Text(
                  p['billing_mode'] == 'PREPAID'
                      ? 'Home Wallet'
                      : 'Monitoring only',
                ),
                trailing: p['billing_mode'] == 'PREPAID'
                    ? const Icon(Icons.chevron_right)
                    : null,
                onTap: p['billing_mode'] != 'PREPAID'
                    ? null
                    : () => openV2<void>(
                        context,
                        V2Wallet(
                          api: api,
                          owner: owner,
                          propertyId: p['id'] as String,
                        ),
                      ),
              ),
            ),
          ),
        if ((data['items'] as List).isEmpty && owner)
          const SizedBox(
            height: 220,
            child: EmptyView(
              title: 'No Home Wallets',
              message: 'Create a prepaid Property to get started.',
            ),
          ),
      ],
    ],
  );
}

class V2TenantDirectory extends StatelessWidget {
  const V2TenantDirectory({required this.api, super.key});
  final ApiClient api;
  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Tenants',
    load: () async {
      final tenants = <Data>[];
      for (final p in await api.records('properties')) {
        for (final t in await api.records(
          "properties/${p['id']}/tenant-summary",
        )) {
          if (t['status'] == 'ACTIVE') {
            tenants.add({...t, 'property_name': p['name']});
          }
        }
      }
      return {'items': tenants};
    },
    content: (context, data, refresh) => [
      if ((data['items'] as List).isEmpty)
        const SizedBox(
          height: 220,
          child: EmptyView(
            title: 'No tenants',
            message: 'Approved tenants will appear here.',
          ),
        ),
      for (final tenant in (data['items'] as List).cast<Data>())
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Card(
            child: ListTile(
              leading: profileAvatar(
                tenant['avatar'] as String?,
                tenant['username'] as String?,
              ),
              title: Text(
                tenant['username'] as String? ?? 'Tenant',
                style: const TextStyle(fontWeight: FontWeight.bold),
              ),
              subtitle: Text(tenant['property_name'] as String),
            ),
          ),
        ),
    ],
  );
}

class V2Wallet extends StatelessWidget {
  const V2Wallet({
    required this.api,
    required this.owner,
    this.propertyId,
    super.key,
  });
  final ApiClient api;
  final bool owner;
  final String? propertyId;
  @override
  Widget build(BuildContext context) => V2Page(
    title: propertyId == null ? 'Personal Wallet' : 'Home Wallet',
    dataTitle: (data) => propertyId == null
        ? 'Personal Wallet'
        : '${(data['wallet'] as Data)['property_name'] ?? 'Property'} · Home Wallet',
    load: () async {
      if (propertyId == null) {
        final wallet = await api.request('GET', 'wallets/personal');
        List<Data> homes = [];
        var homeUnavailable = false;
        try {
          if (api.environment.simulationEnabled) {
            homes = await api.records('wallets/home');
          }
        } on ApiFailure {
          homeUnavailable = true;
        }
        return {
          'wallet': wallet,
          'homes': homes,
          'home_unavailable': homeUnavailable,
        };
      }
      final homes = !api.environment.simulationEnabled
          ? <Data>[]
          : await api.records('wallets/home');
      final matches = homes.where((w) => w['property_id'] == propertyId);
      if (matches.length != 1) {
        throw const ApiFailure('Home Wallet is unavailable.');
      }
      return {
        'wallet': matches.single,
        'homes': homes,
        'bills': await api.records('properties/$propertyId/bills'),
      };
    },
    content: (context, data, refresh) {
      final wallet = data['wallet'] as Data,
          homes = (data['homes'] as List).cast<Data>();
      final bills = (data['bills'] as List? ?? []).cast<Data>();
      final current = bills
          .where((b) => b['period_key'] == monthKey(malaysiaNow()))
          .firstOrNull;
      Future<void> operation(String kind) async {
        await openV2<void>(
          context,
          WalletOperationPage(
            api: api,
            walletId: wallet['id'] as String,
            kind: kind,
            homes: homes,
            demoCheckout: kind == 'topup',
            consumer: true,
            availableSen: wallet['available_sen'] as int,
          ),
        );
        refresh();
      }

      return [
        MetricTile(
          'Demo Balance',
          money(wallet['available_sen'] as int),
          propertyId == null
              ? 'Personal simulated funds · not real money'
              : 'Shared Property credit · not an individual Tenant balance',
          icon: Icons.account_balance_wallet_outlined,
          highlight: true,
        ),
        const SizedBox(height: 20),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            if (propertyId == null || owner)
              FilledButton(
                onPressed: () => operation('topup'),
                child: const Text('Top Up'),
              ),
            if (propertyId == null)
              OutlinedButton(
                onPressed: homes.isEmpty ? null : () => operation('transfer'),
                child: const Text('Transfer'),
              ),
            if (propertyId != null && !owner)
              OutlinedButton(
                onPressed: () =>
                    openHomeTransfer(context, api, wallet, refresh),
                child: const Text('Add Credit'),
              ),
          ],
        ),
        if (propertyId == null && data['home_unavailable'] == true)
          const Notice(
            'Your Home Wallet could not be loaded. You can still use your Personal Wallet and try refreshing the transfer destination.',
          ),
        if (propertyId == null &&
            homes.isEmpty &&
            data['home_unavailable'] != true)
          const Text('Join an eligible prepaid Property to transfer credit.'),
        if (propertyId != null && !owner)
          const Text(
            'Add Credit transfers funds from your Personal Wallet with your confirmation.',
          ),
        if (propertyId != null) ...[
          const SizedBox(height: 20),
          Text(
            'Current month charges: ${current == null ? 'Awaiting assessment' : money(current['assessed_sen'] as int)}',
          ),
          Text("Outstanding: ${money(outstandingTotal(bills))}"),
          if (current == null)
            const Notice(
              'Current-month billing has not been assessed yet. An effective rate and eligible readings are required.',
            ),
        ],
        if (propertyId != null)
          ListTile(
            leading: const Icon(Icons.receipt_long_outlined),
            title: const Text('Outstanding Payments'),
            subtitle: const Text('Select bills and pay using your wallet'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () async {
              await openV2<void>(
                context,
                V2OutstandingPayments(
                  api: api,
                  propertyId: propertyId!,
                  owner: owner,
                ),
              );
              refresh();
            },
          ),
        if (propertyId == null)
          for (final home in homes)
            ListTile(
              leading: const Icon(Icons.receipt_long_outlined),
              title: Text(
                'Outstanding Payments · ${home['property_name'] ?? 'Home Wallet'}',
              ),
              trailing: const Icon(Icons.chevron_right),
              onTap: () async {
                await openV2<void>(
                  context,
                  V2OutstandingPayments(
                    api: api,
                    propertyId: home['property_id'] as String,
                    owner: false,
                  ),
                );
                refresh();
              },
            ),
        ListTile(
          title: const Text('Transaction History'),
          subtitle: Text(
            !owner && propertyId != null
                ? 'Only permitted entries are shown; this is not a complete shared statement.'
                : 'Recorded Demo transactions',
          ),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => openV2<void>(
            context,
            WalletHistoryPage(
              api: api,
              walletId: wallet['id'] as String,
              consumer: true,
            ),
          ),
        ),
        if (propertyId != null)
          ListTile(
            title: const Text('Electricity Bills'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openV2<void>(
              context,
              V2Bills(api: api, propertyId: propertyId!, owner: owner),
            ),
          ),
      ];
    },
  );
}

class V2Bills extends StatelessWidget {
  const V2Bills({
    required this.api,
    required this.propertyId,
    required this.owner,
    this.archived = false,
    super.key,
  });
  final ApiClient api;
  final String propertyId;
  final bool owner;
  final bool archived;
  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Electricity Bills',
    load: () async {
      final items = await api.records('properties/$propertyId/bills');
      items.sort(
        (a, b) =>
            (b['period_key'] as String).compareTo(a['period_key'] as String),
      );
      return {'items': items};
    },
    content: (context, data, refresh) => [
      const Notice(
        'EaZy Demo bills use valid recorded usage and are not official TNB bills. Missing consumption is not assumed to be zero.',
      ),
      if (archived) const Notice('Archived billing history is read-only.'),
      if (!archived)
        MetricTile(
          'Unpaid closed bills',
          money(outstandingTotal((data['items'] as List).cast<Data>())),
          'Select the monthly bills you want to pay',
          icon: Icons.receipt_long_outlined,
          highlight: true,
        ),
      if (!archived)
        FilledButton(
          onPressed: outstandingTotal((data['items'] as List).cast<Data>()) == 0
              ? null
              : () async {
                  await openV2<void>(
                    context,
                    V2OutstandingPayments(
                      api: api,
                      propertyId: propertyId,
                      owner: owner,
                    ),
                  );
                  refresh();
                },
          child: const Text('Pay outstanding bills'),
        ),
      if ((data['items'] as List).isEmpty)
        const Text(
          'No electricity assessments or bills yet. A valid source and an effective price are required.',
        ),
      for (final bill in data['items'] as List)
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Card(
            child: ListTile(
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 18,
                vertical: 12,
              ),
              title: Text(
                '${formatMonth(bill['period_key'])} · ${money((bill['outstanding_sen'] as int) > 0 ? bill['outstanding_sen'] as int : bill['assessed_sen'] as int)}',
              ),
              subtitle: Text(
                "${bill['status'] == 'OPEN'
                    ? (archived ? 'Last assessment' : 'Current assessment')
                    : payableBill(Map<String, Object?>.from(bill as Map))
                    ? 'Unpaid'
                    : 'Paid'} · ${displayQuantity(bill['observed_kwh'], 'kWh')}\nPaid ${money(bill['collected_sen'] as int)} · Outstanding ${money(bill['outstanding_sen'] as int)}${bill['due_at'] == null ? '' : '\nDue ${formatMyt(bill['due_at'])}'}",
              ),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => openV2<void>(
                context,
                V2Page(
                  title: 'Bill Details',
                  load: () => api.request(
                    'GET',
                    "properties/$propertyId/bills/${bill['id']}",
                  ),
                  content: (context, detail, refresh) => [
                    MetricTile(
                      detail['status'] == 'CLOSED'
                          ? 'Amount due'
                          : (archived
                                ? 'Unpaid at archive'
                                : 'Current unpaid usage'),
                      money(detail['outstanding_sen'] as int),
                      '${formatMonth(detail['period_key'])} · ${detail['due_at'] == null ? 'Monthly assessment' : 'Due ${formatMyt(detail['due_at'])}'}',
                      icon: Icons.receipt_long_outlined,
                    ),
                    const SizedBox(height: 12),
                    SectionCard(
                      title: 'Bill summary',
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          ListTile(
                            contentPadding: EdgeInsets.zero,
                            title: const Text('Electricity used'),
                            trailing: Text(
                              displayQuantity(detail['observed_kwh'], 'kWh'),
                            ),
                          ),
                          ListTile(
                            contentPadding: EdgeInsets.zero,
                            title: const Text('Total electricity cost'),
                            trailing: Text(
                              money(detail['assessed_sen'] as int),
                            ),
                          ),
                          ListTile(
                            contentPadding: EdgeInsets.zero,
                            title: const Text('Amount paid'),
                            trailing: Text(
                              money(detail['collected_sen'] as int),
                            ),
                          ),
                          ListTile(
                            contentPadding: EdgeInsets.zero,
                            title: const Text('Outstanding'),
                            trailing: Text(
                              money(detail['outstanding_sen'] as int),
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (detail['billing_coverage'] is Map &&
                        (detail['billing_coverage']
                                as Map)['has_unallocated'] ==
                            true)
                      Notice(
                        'Unallocated usage excluded from charges. ${(detail['billing_coverage'] as Map)['excluded_observed_kwh']} kWh of observed gap usage; ${(detail['billing_coverage'] as Map)['unallocated_readings']} crossing readings could not be assigned to this month.',
                      ),
                    StatusPill(
                      detail['overdue'] == true
                          ? 'Overdue'
                          : detail['status'] == 'CLOSED'
                          ? (detail['outstanding_sen'] as int) == 0
                                ? 'Paid'
                                : 'Unpaid'
                          : (archived
                                ? 'Last assessment'
                                : 'Current assessment'),
                      warning: detail['overdue'] == true,
                    ),
                    const SizedBox(height: 20),
                    SectionCard(
                      title: 'Electricity charge breakdown',
                      child: Column(
                        children: [
                          for (final entry
                              in (detail['components'] as Map).entries)
                            ListTile(
                              contentPadding: EdgeInsets.zero,
                              title: Text(
                                billingComponentLabel(entry.key as String),
                              ),
                              trailing: Text(money(entry.value as int)),
                            ),
                        ],
                      ),
                    ),
                    if (detail['applied_pricing'] is Map) ...[
                      Text(
                        (detail['applied_pricing'] as Map)['mode'] ==
                                'TNB_DOMESTIC_GENERAL'
                            ? 'TNB Domestic General'
                            : "Custom Rate: RM${(detail['applied_pricing'] as Map)['rate_rm_per_kwh']}/kWh",
                      ),
                      Text(
                        "Effective: ${formatMonth((detail['applied_pricing'] as Map)['effective_month'])}",
                      ),
                    ],
                    if (detail['tariff_evidence'] is Map) ...[
                      Text(
                        'Tariff protection threshold: ${(detail['tariff_evidence'] as Map)['protection_kwh']} kWh',
                      ),
                      if ((detail['tariff_evidence']
                              as Map)['afa_rate_rm_per_kwh'] !=
                          null)
                        Text(
                          'Monthly AFA: RM${(detail['tariff_evidence'] as Map)['afa_rate_rm_per_kwh']}/kWh',
                        ),
                    ],
                    if (detail['pricing_start_at'] != null)
                      Text(
                        'Pricing activated: ${formatMyt(detail['pricing_start_at'])}',
                      ),
                    const Text('Recorded payments and refunds'),
                    for (final row in detail['settlements'] as List? ?? [])
                      Text(
                        "${money(row['amount_sen'] as int)} · ${formatMyt(row['posted_at'])} · Demo",
                      ),
                    if (detail['settlements_incomplete'] == true)
                      const Text(
                        'Only permitted records are shown; this is not a complete shared statement.',
                      ),
                  ],
                ),
              ),
            ),
          ),
        ),
    ],
  );
}

class V2OutstandingPayments extends StatefulWidget {
  const V2OutstandingPayments({
    required this.api,
    required this.propertyId,
    required this.owner,
    super.key,
  });
  final ApiClient api;
  final String propertyId;
  final bool owner;

  @override
  State<V2OutstandingPayments> createState() => _V2OutstandingPaymentsState();
}

class _V2OutstandingPaymentsState extends State<V2OutstandingPayments> {
  final selected = <String>{};
  late Future<Data> pending;
  Data? request;
  Data? receipt;
  String? error;
  bool busy = false;
  Timer? scopeTimer;

  String get walletName => widget.owner ? 'Home Wallet' : 'Personal Wallet';

  @override
  void initState() {
    super.initState();
    pending = load();
    scopeTimer = Timer.periodic(const Duration(seconds: 15), (_) async {
      if (!mounted || busy) return;
      try {
        await widget.api.request(
          'GET',
          'properties/${widget.propertyId}/point',
        );
      } on ApiFailure catch (failure) {
        if (mounted && const {401, 403, 404}.contains(failure.status)) {
          setState(() {
            selected.clear();
            request = null;
            receipt = null;
            pending = Future<Data>.error(failure)..ignore();
          });
        }
      }
    });
  }

  @override
  void dispose() {
    scopeTimer?.cancel();
    super.dispose();
  }

  Future<Data> load() async {
    final bills = (await widget.api.records(
      'properties/${widget.propertyId}/bills',
    )).where(payableBill).toList();
    bills.sort(
      (a, b) =>
          (a['period_key'] as String).compareTo(b['period_key'] as String),
    );
    final wallet = widget.owner
        ? (await widget.api.records('wallets/home'))
              .firstWhere((w) => w['property_id'] == widget.propertyId)
        : await widget.api.request('GET', 'wallets/personal');
    return {'bills': bills, 'balance': wallet['available_sen']};
  }

  void refresh() {
    if (busy || request != null) return;
    setState(() {
      selected.clear();
      pending = load();
      error = null;
    });
  }

  Future<void> pay(int total) async {
    if (busy || receipt != null) return;
    if (request == null) {
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Confirm bill payment'),
          content: Text(
            'Pay ${money(total)} from your $walletName for ${selected.length} selected bill(s)?',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(context, true),
              child: const Text('Confirm payment'),
            ),
          ],
        ),
      );
      if (confirmed != true || !mounted) return;
      request = {
        'bill_ids': selected.toList()..sort(),
        'expected_total_sen': total,
        'idempotency_key': newKey(),
      };
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final result = await widget.api.request(
        'POST',
        'properties/${widget.propertyId}/bills/pay',
        body: request!,
      );
      if (!mounted) return;
      setState(() {
        request = null;
        if (result['status'] == 'posted') {
          receipt = result;
        } else {
          error = 'Payment declined. Top up your wallet or select fewer bills.';
          selected.clear();
          pending = load();
        }
      });
    } on ApiFailure catch (failure) {
      if (!mounted) return;
      setState(() {
        error = failure.message;
        if (failure.status == 409 || failure.status == 422) {
          request = null;
          selected.clear();
          pending = load();
        }
      });
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Outstanding Payments'),
      actions: [
        IconButton(
          onPressed: busy || request != null ? null : refresh,
          icon: const Icon(Icons.refresh),
          tooltip: 'Refresh',
        ),
      ],
    ),
    body: receipt != null
        ? ProductBody(
            children: [
              const Icon(Icons.check_circle_outline, size: 56),
              Text(
                'Payment successful',
                style: Theme.of(context).textTheme.headlineSmall,
              ),
              MetricTile(
                'Bills paid',
                money(receipt!['amount_sen'] as int),
                '${(receipt!['bill_ids'] as List).length} selected electricity bill(s)',
                icon: Icons.check_circle_outline,
              ),
              FilledButton(
                onPressed: () => openV2<void>(
                  context,
                  ReceiptPage(
                    api: widget.api,
                    receiptId: receipt!['receipt_id'] as String,
                  ),
                ),
                child: const Text('View receipt'),
              ),
              OutlinedButton(
                onPressed: () => Navigator.pop(context),
                child: const Text('Done'),
              ),
            ],
          )
        : FutureBuilder<Data>(
            future: pending,
            builder: (context, snapshot) {
              if (snapshot.hasError) {
                return ErrorView(
                  message: failure(snapshot.error),
                  onRetry: refresh,
                );
              }
              if (!snapshot.hasData) return const LoadingView();
              final bills = (snapshot.data!['bills'] as List).cast<Data>();
              final balance = snapshot.data!['balance'] as int;
              final total = bills
                  .where((bill) => selected.contains(bill['id']))
                  .fold<int>(
                    0,
                    (sum, bill) => sum + (bill['outstanding_sen'] as int),
                  );
              final locked = busy || request != null;
              return Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 760),
                  child: Column(
                    children: [
                      Expanded(
                        child: ProductBody(
                          children: [
                            MetricTile(
                              'Total outstanding',
                              money(outstandingTotal(bills)),
                              'Closed monthly electricity bills',
                              icon: Icons.receipt_long_outlined,
                              highlight: true,
                            ),
                            const SizedBox(height: 12),
                            SectionCard(
                              title: 'Payment source',
                              child: ListTile(
                                leading: const Icon(
                                  Icons.account_balance_wallet_outlined,
                                ),
                                title: Text(walletName),
                                trailing: Text(
                                  money(balance),
                                  style: Theme.of(context)
                                      .textTheme
                                      .titleMedium,
                                ),
                                subtitle: const Text('Available Demo balance'),
                              ),
                            ),
                            const SizedBox(height: 16),
                            if (bills.isEmpty)
                              const Notice(
                                'No outstanding bills. Your closed bills are fully paid.',
                              ),
                            if (bills.isNotEmpty)
                              SectionCard(
                                title: 'Select bills',
                                child: Column(
                                  children: [
                                    CheckboxListTile(
                                      title: const Text('Select all'),
                                      controlAffinity:
                                          ListTileControlAffinity.leading,
                                      value: selected.length == bills.length,
                                      onChanged: locked || bills.length > 50
                                          ? null
                                          : (value) => setState(() {
                                              selected.clear();
                                              if (value == true) {
                                                selected.addAll(
                                                  bills.map(
                                                    (bill) =>
                                                        bill['id'] as String,
                                                  ),
                                                );
                                              }
                                            }),
                                    ),
                                    for (final bill in bills) ...[
                                      const Divider(height: 1),
                                      CheckboxListTile(
                                        value: selected.contains(bill['id']),
                                        controlAffinity:
                                            ListTileControlAffinity.leading,
                                        title: Row(
                                          children: [
                                            Expanded(
                                              child: Text(
                                                formatMonth(bill['period_key']),
                                              ),
                                            ),
                                            Text(
                                              money(
                                                bill['outstanding_sen'] as int,
                                              ),
                                              style: Theme.of(context)
                                                  .textTheme
                                                  .titleMedium,
                                            ),
                                          ],
                                        ),
                                        subtitle: Text(
                                          'Due ${bill['due_at'] == null ? 'Unavailable' : formatDate(bill['due_at'])}',
                                        ),
                                        onChanged:
                                            locked ||
                                                (selected.length >= 50 &&
                                                    !selected.contains(
                                                      bill['id'],
                                                    ))
                                            ? null
                                            : (value) => setState(() {
                                                final id = bill['id'] as String;
                                                if (value == true) {
                                                  selected.add(id);
                                                } else {
                                                  selected.remove(id);
                                                }
                                              }),
                                      ),
                                    ],
                                  ],
                                ),
                              ),
                            if (bills.length > 50)
                              const Notice(
                                'You may select up to 50 bills in one payment.',
                              ),
                            if (error != null) Notice(error!),
                            if (request != null && !busy)
                              const Notice(
                                'Payment status is uncertain. Retry the same confirmed selection.',
                              ),
                            if (total > balance)
                              const Notice(
                                'Wallet balance is insufficient. Top up or select fewer bills.',
                              ),
                          ],
                        ),
                      ),
                      SafeArea(
                        top: false,
                        child: Container(
                          decoration: const BoxDecoration(
                            color: Colors.white,
                            border: Border(
                              top: BorderSide(color: EaZyColors.border),
                            ),
                          ),
                          child: Padding(
                            padding: const EdgeInsets.all(16),
                            child: Row(
                              children: [
                                Expanded(
                                  child: Column(
                                    mainAxisSize: MainAxisSize.min,
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text('${selected.length} selected'),
                                      Text(
                                        money(total),
                                        style: Theme.of(context)
                                            .textTheme
                                            .titleLarge,
                                      ),
                                    ],
                                  ),
                                ),
                                FilledButton(
                                  onPressed:
                                      busy ||
                                          (request == null &&
                                              (total == 0 || total > balance))
                                      ? null
                                      : () => pay(total),
                                  child: Text(
                                    busy
                                        ? 'Processing…'
                                        : request == null
                                        ? 'Pay bills'
                                        : 'Retry payment',
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
  );
}

class V2Supply extends StatelessWidget {
  const V2Supply({
    required this.api,
    required this.propertyId,
    required this.owner,
    super.key,
  });
  final ApiClient api;
  final String propertyId;
  final bool owner;
  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Electricity Supply',
    load: () => api.request('GET', 'properties/$propertyId/supply'),
    content: (context, state, refresh) => [
      const Notice(
        'Demo control only. No physical switching. Physical electricity supply remains Unknown.',
      ),
      MetricTile(
        'Requested supply',
        statusLabel(state['desired']),
        state['online'] == true
            ? 'Meter report is fresh'
            : 'Meter offline or unavailable',
        icon: Icons.power_settings_new_outlined,
      ),
      Text(
        'Last simulated acknowledgement: ${statusLabel(state['simulated_confirmed_supply'])}',
      ),
      Text("Command: ${statusLabel((state['command'] as Map?)?['status'])}"),
      Text(
        state['owner_stop'] == true
            ? 'Owner Stop is active'
            : 'Owner Stop is not active',
      ),
      if (state['safety_lock'] == true) const Notice('Safety Lock is active'),
      if (state['overdue'] == true) const Notice('Outstanding bill is overdue'),
      if (owner)
        Wrap(
          spacing: 12,
          children: [
            for (final action in ['STOP', 'RESTORE'])
              OutlinedButton(
                onPressed: () async {
                  final reason = TextEditingController();
                  final accepted = await showDialog<String>(
                    context: context,
                    useRootNavigator: false,
                    builder: (c) => AlertDialog(
                      title: Text(
                        action == 'STOP'
                            ? 'Stop simulated supply?'
                            : 'Restore simulated supply?',
                      ),
                      content: TextField(
                        controller: reason,
                        decoration: const InputDecoration(labelText: 'Reason'),
                      ),
                      actions: [
                        TextButton(
                          onPressed: () => Navigator.pop(c),
                          child: const Text('Cancel'),
                        ),
                        FilledButton(
                          onPressed: () {
                            if (reason.text.trim().isNotEmpty) {
                              Navigator.pop(c, reason.text.trim());
                            }
                          },
                          child: const Text('Confirm'),
                        ),
                      ],
                    ),
                  );
                  if (accepted != null && context.mounted) {
                    await perform(
                      context,
                      () => api.request(
                        'POST',
                        'properties/$propertyId/supply/actions',
                        body: {
                          'action': action,
                          'reason': accepted,
                          'confirmed': true,
                          'idempotency_key': newKey(),
                        },
                      ),
                    );
                    refresh();
                  }
                },
                child: Text(action == 'STOP' ? 'Stop' : 'Restore'),
              ),
          ],
        ),
    ],
  );
}

class V2Inbox extends StatelessWidget {
  const V2Inbox({required this.api, this.owner = false, super.key});
  final ApiClient api;
  final bool owner;
  @override
  Widget build(BuildContext context) => !api.environment.simulationEnabled
      ? Scaffold(
          appBar: AppBar(title: const Text('Notifications')),
          body: const Center(
            child: Text(
              'The in-app inbox is unavailable in this Staging configuration.',
            ),
          ),
        )
      : V2Page(
          title: 'Notifications',
          load: () async {
            final attention = <String>[];
            if (owner) {
              for (final p in await api.records('properties')) {
                if (p['schema_version'] != 2) continue;
                final overview = await propertyOverview(
                  api,
                  p,
                  owner: true,
                  includeAnalysis: false,
                );
                attention.addAll(
                  (overview['attention'] as List).cast<String>(),
                );
              }
            }
            return {
              'items': await api.records('notifications'),
              'attention': attention,
              'push': await api.request('GET', 'notifications/push-preference'),
            };
          },
          content: (context, data, refresh) {
            final rows = (data['items'] as List).cast<Data>()
              ..sort(
                (a, b) => '${b['created_at']}'.compareTo('${a['created_at']}'),
              );
            return [
              SwitchListTile(
                title: const Text('Push notifications'),
                subtitle: Text(
                  api.environment.sparkLocal
                      ? 'Receive updates when EaZy is in the background on Android.'
                      : 'Save your preference. Background delivery requires Firebase setup.',
                ),
                value: (data['push'] as Data)['enabled'] == true,
                onChanged: (enabled) async {
                  await perform(context, () async {
                    await setPushPreference(api, enabled);
                    return <String, Object?>{};
                  });
                  refresh();
                },
              ),
              if ((data['attention'] as List).isNotEmpty)
                SectionCard(
                  title: 'Needs attention',
                  child: Column(
                    children: [
                      for (final item in data['attention'] as List)
                        ListTile(
                          leading: const Icon(Icons.info_outline),
                          title: Text(item as String),
                        ),
                    ],
                  ),
                ),
              if (rows.isEmpty) const Text('No notifications available.'),
              for (final row in rows)
                ListTile(
                  leading: Icon(
                    row['read_at'] == null
                        ? Icons.mark_email_unread_outlined
                        : Icons.drafts_outlined,
                  ),
                  title: Text(row['title'] as String),
                  subtitle: Text(formatMyt(row['created_at'])),
                  onTap: () async {
                    final result = await perform(
                      context,
                      () => api.request(
                        'POST',
                        "notifications/${row['id']}/read",
                        body: {},
                      ),
                    );
                    if (result == null || !context.mounted) return;
                    final target = row['target'] as String? ?? '';
                    if (target.startsWith('receipt:')) {
                      await openV2<void>(
                        context,
                        ReceiptPage(api: api, receiptId: target.substring(8)),
                      );
                    } else if (row['property_id'] is String) {
                      final id = row['property_id'] as String;
                      await openV2<void>(
                        context,
                        target == 'tenants' && owner
                            ? V2Tenants(api: api, propertyId: id)
                            : target == 'wallet'
                            ? V2Wallet(api: api, propertyId: id, owner: owner)
                            : target == 'supply'
                            ? V2Supply(api: api, propertyId: id, owner: owner)
                            : target.startsWith('bill')
                            ? V2Bills(api: api, propertyId: id, owner: owner)
                            : V2PropertyDetail(
                                api: api,
                                propertyId: id,
                                owner: owner,
                              ),
                      );
                    } else if (target == 'property' && !owner) {
                      await openV2<void>(context, TenantProperty(api: api));
                    }
                    refresh();
                  },
                ),
            ];
          },
        );
}

class V2Account extends StatelessWidget {
  const V2Account({
    required this.api,
    required this.identity,
    required this.profile,
    super.key,
  });
  final ApiClient api;
  final IdentityGateway identity;
  final IdentityProfile profile;
  void settings(BuildContext context, String section) {
    if (identity is! AccountIdentityGateway) return;
    openV2<void>(
      context,
      Scaffold(
        appBar: AppBar(
          title: Text(
            section == 'profile' ? 'My Profile' : 'Password and Security',
          ),
        ),
        body: ProductBody(
          children: [
            AccountSettings(
              api: api,
              identity: identity as AccountIdentityGateway,
              section: section,
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Account')),
    body: ProductBody(
      children: [
        ListTile(
          leading: const Icon(Icons.person_outline),
          title: const Text(
            'My Profile',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          trailing: const Icon(Icons.chevron_right),
          onTap: identity is AccountIdentityGateway
              ? () => settings(context, 'profile')
              : null,
        ),
        const Divider(),
        ExpansionTile(
          leading: const Icon(Icons.security_outlined),
          title: const Text(
            'Settings and Privacy',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          children: [
            ListTile(
              title: const Text('Password and Security'),
              trailing: const Icon(Icons.chevron_right),
              onTap: identity is AccountIdentityGateway
                  ? () => settings(context, 'security')
                  : null,
            ),
          ],
        ),
        ExpansionTile(
          leading: const Icon(Icons.help_outline),
          title: const Text(
            'Help and Support',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          children: [
            for (final topic in SupportTopic.values)
              ListTile(
                leading: Icon(topic.icon),
                title: Text(topic.title),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => openV2<void>(
                  context,
                  SupportPage(topic: topic, owner: profile.role == 'OWNER'),
                ),
              ),
          ],
        ),
        const Divider(),
        ListTile(
          leading: const Icon(Icons.logout),
          title: const Text(
            'Log Out',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          onTap: () async {
            await perform(context, () async {
              await identity.signOut();
              return <String, Object?>{};
            });
          },
        ),
      ],
    ),
  );
}
