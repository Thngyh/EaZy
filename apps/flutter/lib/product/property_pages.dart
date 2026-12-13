import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../auth/account_gateway.dart';
import '../auth/account_settings.dart';
import '../auth/identity_gateway.dart';
import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../management/management.dart'
    show Data, JoinPage, confirm, failure, perform;
import '../pricing/pricing.dart';
import '../alerts/alerts.dart';
import '../reports/reports.dart';
import '../wallets/wallets.dart';

Future<T?> openV2<T>(BuildContext context, Widget page) =>
    Navigator.of(context).push<T>(
      PageRouteBuilder<T>(
        pageBuilder: (_, _, _) => page,
        transitionDuration: Duration.zero,
        reverseTransitionDuration: Duration.zero,
      ),
    );
String modeLabel(Data p) => p['billing_mode'] == 'PREPAID'
    ? 'Rental · Prepaid'
    : p['usage'] == 'SELF_USE'
    ? 'Self-use · Monitoring Only'
    : 'Rental · Monitoring Only';

Future<Data> propertyOverview(
  ApiClient api,
  Data p, {
  required bool owner,
}) async {
  final id = p['id'] as String;
  final point = await api.request('GET', 'properties/$id/point');
  final base = "monitoring-points/${point['id']}";
  final live = await api.request('GET', '$base/live');
  final preview = await api.request('GET', '$base/billing/preview');
  final analysis = api.environment.analysisEnabled
      ? await api.request('GET', '$base/analysis')
      : null;
  final alerts = api.environment.isStaging
      ? <Data>[]
      : await api.records('$base/alerts');
  final wallets = p['billing_mode'] == 'PREPAID' && !api.environment.isStaging
      ? (await api.records('wallets/home'))
            .where((w) => w['property_id'] == id)
            .toList()
      : <Data>[];
  final bills = wallets.isEmpty
      ? <Data>[]
      : await api.records('properties/$id/bills');
  final outstanding = bills.fold<int>(
    0,
    (sum, b) => sum + (b['outstanding_sen'] as int),
  );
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
        "${point['active_binding_id'] == null ? 'No Meter Connected' : statusLabel(live['freshness'])} · ${preview['observed_kwh'] == null ? 'Usage unknown' : "${preview['observed_kwh']} kWh recorded"}${wallets.length == 1 ? " · ${money(wallets.single['available_sen'] as int)} Demo credit" : ''}",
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

/// Shared existing loading/error/body components; never show retained data after
/// a denied refresh. Poll beneath dialogs too so revocation clears protected routes.
class V2Page extends StatefulWidget {
  const V2Page({
    required this.title,
    required this.load,
    required this.content,
    this.resolved,
    super.key,
  });
  final String title;
  final Future<Data> Function() load;
  final Widget? Function(BuildContext, Data)? resolved;
  final List<Widget> Function(BuildContext, Data, VoidCallback) content;
  @override
  State<V2Page> createState() => _V2PageState();
}

class _V2PageState extends State<V2Page> {
  late Future<Data> pending;
  Timer? timer;
  @override
  void initState() {
    super.initState();
    pending = widget.load();
    pending.ignore();
    timer = Timer.periodic(const Duration(seconds: 15), (_) {
      if (mounted) refresh();
    });
  }

  void refresh() {
    if (mounted) {
      final next = widget.load();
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
      title: Text(widget.title),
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
    load: () async {
      final items = await api.records('properties');
      final summaries = <String, Data>{};
      final requests = <Data>[];
      for (final p in items.where((p) => p['schema_version'] == 2)) {
        requests.addAll(
          await api.records("properties/${p['id']}/join-requests"),
        );
        summaries[p['id'] as String] = await propertyOverview(
          api,
          p,
          owner: true,
        );
      }
      return {'items': items, 'summaries': summaries, 'requests': requests};
    },
    content: (context, data, refresh) {
      final items = (data['items'] as List).cast<Data>();
      final summaries = data['summaries'] as Map<String, Data>;
      final requests = (data['requests'] as List)
          .where((r) => r['status'] == 'PENDING')
          .length;
      final attention = summaries.values
          .expand((v) => v['attention'] as List)
          .cast<String>()
          .toList();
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
        if (home) ...[
          const PageHeading(
            'Your electricity, at a glance',
            'Choose a property for recorded usage, costs and actions.',
          ),
          MetricTile(
            'My Properties',
            '${items.length}',
            'Usage is shown per property; coverage is not assumed to be additive.',
            icon: Icons.home_outlined,
          ),
          const SizedBox(height: 20),
          const Text('Needs Attention'),
          if (requests > 0)
            Text(
              '$requests join request${requests == 1 ? '' : 's'} awaiting review',
            ),
          if (attention.isEmpty && requests == 0)
            const Text(
              'No current issues were identified from the available status. Usage analysis may still need history.',
            ),
          for (final message in attention) Text(message),
          const SizedBox(height: 20),
        ],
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
                    subtitle: Text(
                      summaries[p['id']]?['description'] as String? ??
                          'Existing records require review',
                    ),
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
    title: usage ? 'Usage' : 'Home',
    load: () async => {
      'items': await api.records('properties'),
      'requests': await api.records('join-requests'),
    },
    resolved: (context, data) {
      final items = (data['items'] as List).cast<Data>();
      if (items.length != 1 || items.single['schema_version'] != 2) return null;
      final p = items.single;
      return usage
          ? ReportsPage(
              api: api,
              pointId: p['monitoring_point_id'] as String,
              consumer: true,
            )
          : V2PropertyDetail(
              api: api,
              propertyId: p['id'] as String,
              owner: false,
            );
    },
    content: (context, data, refresh) {
      final items = (data['items'] as List).cast<Data>();
      if (items.length > 1) {
        return [
          const Notice(
            'Existing memberships need review before V2 Property access.',
          ),
        ];
      }
      if (items.isEmpty) {
        return [
          const PageHeading(
            'Join your Property',
            'Enter your Owner’s invitation code. Approval is required before access.',
          ),
          if ((data['requests'] as List).any((r) => r['status'] == 'PENDING'))
            const Notice('Waiting for Approval'),
          FilledButton(
            onPressed: () async {
              await openV2<void>(context, JoinPage(api: api, consumer: true));
              refresh();
            },
            child: const Text('Join Property'),
          ),
        ];
      }
      final p = items.single;
      if (p['schema_version'] != 2) {
        return [
          PageHeading(
            p['name'] as String? ?? 'My Property',
            'Existing history is retained.',
          ),
          const Notice(
            'Your existing Property needs a scope review before V2 Usage access. No migration or additional access has been applied.',
          ),
        ];
      }
      return [
        PageHeading(p['name'] as String? ?? 'My Property', modeLabel(p)),
        FilledButton(
          onPressed: () => openV2<void>(
            context,
            usage
                ? ReportsPage(
                    api: api,
                    pointId: p['monitoring_point_id'] as String,
                    consumer: true,
                  )
                : V2PropertyDetail(
                    api: api,
                    propertyId: p['id'] as String,
                    owner: false,
                  ),
          ),
          child: Text(usage ? 'Open Electricity Usage' : 'Open My Property'),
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
    title: 'Property',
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
        PageHeading(p['name'] as String, modeLabel(p)),
        ResponsiveGrid(
          children: [
            MetricTile(
              'Current power',
              live['freshness'] == 'FRESH' &&
                      live['quality'] == 'ACCEPTED' &&
                      latest != null
                  ? '${latest['power_w']} W'
                  : 'Unknown',
              statusLabel(live['freshness']),
              icon: Icons.bolt_outlined,
            ),
            MetricTile(
              'Recorded monthly usage',
              preview['observed_kwh'] == null
                  ? 'Unknown'
                  : '${preview['observed_kwh']} kWh',
              'Partial recorded usage',
              icon: Icons.bar_chart_outlined,
            ),
            MetricTile(
              'Estimated monthly cost',
              preview['rounded_preview_sen'] == null
                  ? 'Unavailable'
                  : money(preview['rounded_preview_sen'] as int),
              'Estimate · not an official TNB bill',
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
        if (!owner) ...[
          if ((data['alerts'] as List).isNotEmpty)
            const Notice(
              'Recorded usage or meter alerts need review in Electricity Usage.',
            ),

          if (data['wallet'] is Data) ...[
            MetricTile(
              'Shared Home Wallet',
              money((data['wallet'] as Data)['available_sen'] as int),
              'Demo credit shared by this Property · not personal funds',
              icon: Icons.account_balance_wallet_outlined,
            ),
            Text("Outstanding: ${money(data['outstanding_sen'] as int)}"),
            FilledButton(
              onPressed: () =>
                  openV2<void>(context, V2Wallet(api: api, owner: false)),
              child: const Text('Add Credit'),
            ),
          ],
        ],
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
        if (!api.environment.isStaging)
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
            title: const Text('Tenants'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openV2<void>(
              context,
              V2Tenants(api: api, propertyId: propertyId),
            ),
          ),
        if (p['billing_mode'] == 'PREPAID' && !api.environment.isStaging) ...[
          ListTile(
            leading: const Icon(Icons.account_balance_wallet_outlined),
            title: const Text('Home Wallet'),
            subtitle: const Text('Shared Demo credit'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openV2<void>(
              context,
              V2Wallet(api: api, propertyId: propertyId, owner: owner),
            ),
          ),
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
        leading: Icon(
          Icons.delete_outline,
          color: Theme.of(context).colorScheme.error,
        ),
        title: const Text('Delete Property'),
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
                  'Remove active tenants, disconnect the meter, address credit and outstanding bills, and resolve pending requests. History will be retained.',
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
            'Delete "${p['name']}"?',
            'This removes the Property from normal lists. Required historical records are retained.',
          );
          if (accepted == null || !context.mounted) return;
          final removed = await perform(
            context,
            () => api.request(
              'POST',
              "properties/${p['id']}/remove",
              body: {'expected_version': review['property_version']},
            ),
          );
          if (removed != null && context.mounted) Navigator.pop(context, true);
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
  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Tenants',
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
          ListTile(
            title: const Text('Tenant access request'),
            subtitle: Text('User ID: ${request['tenant_uid']}'),
            trailing: Wrap(
              children: [
                TextButton(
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
                TextButton(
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
              ? TextButton(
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
    title: propertyId == null ? 'My Wallet' : 'Home Wallet',
    load: () async {
      final homes = api.environment.isStaging
          ? <Data>[]
          : await api.records('wallets/home');
      if (propertyId == null) {
        return {
          'wallet': await api.request('GET', 'wallets/personal'),
          'homes': homes,
        };
      }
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
            if (propertyId != null && owner)
              OutlinedButton(
                onPressed: () => operation('adjustment'),
                child: const Text('Adjust Balance'),
              ),
            if (propertyId != null && !owner)
              OutlinedButton(
                onPressed: () =>
                    openV2<void>(context, V2Wallet(api: api, owner: false)),
                child: const Text('Add Credit'),
              ),
          ],
        ),
        if (propertyId != null && !owner)
          const Text(
            'Add Credit opens My Wallet for the same manual Transfer flow.',
          ),
        if (propertyId != null) ...[
          const SizedBox(height: 20),
          Text(
            "Recorded charges: ${money((data['bills'] as List).fold<int>(0, (sum, b) => sum + (b['assessed_sen'] as int)))}",
          ),
          Text(
            "Outstanding: ${money((data['bills'] as List).fold<int>(0, (sum, b) => sum + (b['outstanding_sen'] as int)))}",
          ),
          const Text(
            'Recorded bills only. Missing billing evidence is not a zero usage assessment.',
          ),
        ],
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
              V2Bills(api: api, propertyId: propertyId!),
            ),
          ),
      ];
    },
  );
}

class V2Bills extends StatelessWidget {
  const V2Bills({required this.api, required this.propertyId, super.key});
  final ApiClient api;
  final String propertyId;
  @override
  Widget build(BuildContext context) => V2Page(
    title: 'Electricity Bills',
    load: () async => {
      'items': await api.records('properties/$propertyId/bills'),
    },
    content: (context, data, refresh) => [
      const Notice(
        'EaZy Demo bills use valid recorded usage and are not official TNB bills. Missing consumption is not assumed to be zero.',
      ),
      if ((data['items'] as List).isEmpty)
        const Text(
          'No electricity assessments or bills yet. A valid source and an effective price are required.',
        ),
      for (final bill in data['items'] as List)
        ListTile(
          title: Text(
            '${formatMonth(bill['period_key'])} · ${money(bill['assessed_sen'] as int)}',
          ),
          subtitle: Text(
            "${bill['observed_kwh']} kWh · Paid ${money(bill['collected_sen'] as int)}\nOutstanding ${money(bill['outstanding_sen'] as int)}${bill['due_at'] == null ? '' : '\nDue ${formatMyt(bill['due_at'])}'}",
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
                Text('Period: ${formatMonth(detail['period_key'])}'),
                Text('Recorded usage: ${detail['observed_kwh']} kWh'),
                Text(
                  'Electricity cost: ${money(detail['assessed_sen'] as int)}',
                ),
                Text('Amount paid: ${money(detail['collected_sen'] as int)}'),
                Text('Outstanding: ${money(detail['outstanding_sen'] as int)}'),
                Text(
                  'Due: ${detail['due_at'] == null ? 'Not applicable' : formatMyt(detail['due_at'])}',
                ),
                Text(
                  detail['overdue'] == true
                      ? 'Overdue'
                      : detail['status'] == 'CLOSED'
                      ? 'Closed'
                      : 'Current assessment',
                ),
                const SizedBox(height: 20),
                const Text('Custom Rate electricity charge'),
                for (final value in (detail['components'] as Map).values)
                  Text(money(value as int)),
                if (detail['applied_pricing'] is Map) ...[
                  Text(
                    "Custom Rate: RM${(detail['applied_pricing'] as Map)['rate_rm_per_kwh']}/kWh",
                  ),
                  Text(
                    "Effective: ${formatMonth((detail['applied_pricing'] as Map)['effective_month'])}",
                  ),
                ],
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
    ],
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
  Widget build(BuildContext context) => api.environment.isStaging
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
          load: () async => {'items': await api.records('notifications')},
          content: (context, data, refresh) {
            final rows = (data['items'] as List).cast<Data>()
              ..sort(
                (a, b) => '${b['created_at']}'.compareTo('${a['created_at']}'),
              );
            return [
              const Text(
                'In-app Demo inbox. External push delivery is not enabled.',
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
                            ? V2Bills(api: api, propertyId: id)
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
            section == 'profile' ? 'My Profile' : 'Password & Security',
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
          title: const Text('My Profile'),
          trailing: const Icon(Icons.chevron_right),
          onTap: identity is AccountIdentityGateway
              ? () => settings(context, 'profile')
              : null,
        ),
        if (profile.role == 'TENANT') ...[
          ListTile(
            leading: const Icon(Icons.home_outlined),
            title: const Text('My Property'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openV2<void>(context, TenantProperty(api: api)),
          ),
          ListTile(
            leading: const Icon(Icons.account_balance_wallet_outlined),
            title: const Text('My Wallet'),
            trailing: const Icon(Icons.chevron_right),
            onTap: api.environment.isStaging
                ? null
                : () => openV2<void>(context, V2Wallet(api: api, owner: false)),
          ),
        ],
        const Divider(),
        ExpansionTile(
          leading: const Icon(Icons.security_outlined),
          title: const Text('Settings and Privacy'),
          children: [
            ListTile(
              title: const Text('Password & Security'),
              trailing: const Icon(Icons.chevron_right),
              onTap: identity is AccountIdentityGateway
                  ? () => settings(context, 'security')
                  : null,
            ),
          ],
        ),
        ExpansionTile(
          leading: const Icon(Icons.help_outline),
          title: const Text('Help and Support'),
          children: [
            for (final entry in {
              'Help Centre': 'Add a Property as Owner, or join with an Owner’s code as Tenant. Pricing and a securely provisioned meter can be configured later. My Wallet uses isolated Demo funds only.',
              'Terms & Conditions': 'Demo funds are not real money. When TNB Rate is selected, EaZy calculates electricity charges using the applicable verified TNB Domestic General Tariff. EaZy bills are independently calculated from recorded usage and are not official TNB bills. TNB numerical calculation is currently unavailable pending verification. Custom prices are versioned. Unpaid closed bills have seven days to pay; safe demonstration restrictions apply. This product text requires legal review before public release.',
              'Privacy Policy': 'Property information requires current authorization. Tenants cannot see other Tenants’ private identities or funding. Necessary financial and audit history is retained after Property removal. Public-release privacy terms require review.',
              'About EaZy': 'EaZy · AI-enhanced electricity monitoring. FYP Demo software; no real payment or physical switching.',
            }.entries)
              ListTile(
                title: Text(entry.key),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => openV2<void>(
                  context,
                  Scaffold(
                    appBar: AppBar(title: Text(entry.key)),
                    body: ProductBody(children: [Text(entry.value)]),
                  ),
                ),
              ),
          ],
        ),
        const Divider(),
        ListTile(
          leading: const Icon(Icons.logout),
          title: const Text('Log Out'),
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
