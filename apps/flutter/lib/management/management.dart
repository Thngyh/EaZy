import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../core/api_client.dart';
import '../monitoring/monitoring.dart';
import '../pricing/pricing.dart';
import '../wallets/wallets.dart';
import '../design/states.dart';
import '../design/components.dart';
import 'property_deletion.dart';

typedef Data = Map<String, Object?>;
String value(Data row, String key) => row[key]?.toString() ?? '';
String id(Data row) => value(row, 'id');
int version(Data row) => row['version'] as int;
String failure(Object? error) =>
    error is ApiFailure ? error.message : 'Could not load local data.';

// All records are obtained through authenticated API calls. No direct client database access.
class ManagementHome extends StatefulWidget {
  const ManagementHome({required this.api, required this.profile, super.key});
  final ApiClient api;
  final IdentityProfile profile;
  @override
  State<ManagementHome> createState() => _ManagementHomeState();
}

class _ManagementHomeState extends State<ManagementHome> {
  late Future<List<Data>> properties;
  bool get owner => widget.profile.role == 'OWNER';
  String search = '';
  bool descending = false;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    properties = observeRequest(widget.api.records('properties'));
  });

  Future<void> create() async {
    final fields = await editFields(
      context,
      title: 'Create property',
      kind: 'property',
    );
    if (fields == null || !mounted) {
      return;
    }
    await perform(
      context,
      () => widget.api.request('POST', 'properties', body: fields),
    );
    if (mounted) {
      refresh();
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Padding(
        padding: const EdgeInsets.all(12),
        child: Wrap(
          spacing: 8,
          runSpacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(
              owner ? 'My properties' : 'Authorized properties',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            TextButton(
              onPressed: refresh,
              child: const Text('Refresh properties'),
            ),
            if (widget.api.environment.isStaging)
              const Text('Finance unavailable in Staging')
            else
              OutlinedButton(
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) =>
                        WalletHome(api: widget.api, profile: widget.profile),
                  ),
                ),
                child: const Text('Wallets'),
              ),
            if (owner)
              FilledButton(
                onPressed: create,
                child: const Text('Create property'),
              ),
            if (owner)
              OutlinedButton(
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => DeviceCatalog(api: widget.api),
                  ),
                ),
                child: const Text('Devices'),
              ),
            if (!owner)
              FilledButton(
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => JoinPage(api: widget.api),
                  ),
                ),
                child: const Text('Join property / requests'),
              ),
          ],
        ),
      ),
      Padding(
        padding: const EdgeInsets.fromLTRB(12, 0, 12, 16),
        child: Row(
          children: [
            Expanded(
              child: TextField(
                onChanged: (text) =>
                    setState(() => search = text.trim().toLowerCase()),
                decoration: const InputDecoration(
                  labelText: 'Search fetched properties',
                  prefixIcon: Icon(Icons.search),
                ),
              ),
            ),
            const SizedBox(width: 8),
            IconButton(
              onPressed: () => setState(() => descending = !descending),
              tooltip: descending
                  ? 'Sort name ascending'
                  : 'Sort name descending',
              icon: Icon(descending ? Icons.south : Icons.north),
            ),
          ],
        ),
      ),
      Expanded(
        child: FutureBuilder<List<Data>>(
          future: properties,
          builder: (context, snapshot) {
            if (snapshot.connectionState != ConnectionState.done) {
              return const LoadingView();
            }
            if (snapshot.hasError) {
              return ErrorView(
                message: failure(snapshot.error),
                onRetry: refresh,
              );
            }
            final rows =
                snapshot.data!
                    .where(
                      (row) => '${value(row, 'name')} ${value(row, 'address')}'
                          .toLowerCase()
                          .contains(search),
                    )
                    .toList()
                  ..sort(
                    (a, b) =>
                        (descending ? -1 : 1) *
                        value(a, 'name').compareTo(value(b, 'name')),
                  );
            if (rows.isEmpty) {
              return EmptyView(
                title: 'No properties',
                message: owner ? 'Create your first property.' : 'Submit a join request. Access starts only after Owner approval.',
              );
            }
            return ListView.builder(
              itemCount: rows.length,
              itemBuilder: (context, index) {
                final row = rows[index];
                return Padding(
                  padding: const EdgeInsets.fromLTRB(12, 0, 12, 12),
                  child: Card(
                    child: ListTile(
                      contentPadding: const EdgeInsets.all(16),
                      leading: const Icon(Icons.apartment_outlined),
                      title: Text(value(row, 'name')),
                      subtitle: Text(value(row, 'address')),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () async {
                        await Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => PropertyWorkspace(
                              api: widget.api,
                              propertyId: id(row),
                              owner: owner,
                            ),
                          ),
                        );
                        if (mounted) {
                          refresh();
                        }
                      },
                    ),
                  ),
                );
              },
            );
          },
        ),
      ),
    ],
  );
}

class PropertyWorkspace extends StatefulWidget {
  const PropertyWorkspace({
    required this.api,
    required this.propertyId,
    required this.owner,
    super.key,
  });
  final ApiClient api;
  final String propertyId;
  final bool owner;
  @override
  State<PropertyWorkspace> createState() => _PropertyWorkspaceState();
}

class _PropertyWorkspaceState extends State<PropertyWorkspace> {
  late Future<Map<String, Object>> workspace;
  Timer? timer;
  bool refreshing = false;
  String get base => 'properties/${widget.propertyId}';
  @override
  void initState() {
    super.initState();
    workspace = observeRequest(load());
    timer = Timer.periodic(const Duration(seconds: 30), (_) {
      if (!refreshing && mounted) {
        refresh();
      }
    });
  }

  @override
  void dispose() {
    timer?.cancel();
    super.dispose();
  }

  Future<Map<String, Object>> load() async {
    refreshing = true;
    try {
      final property = await widget.api.request('GET', base);
      final lists = await Future.wait([
        widget.api.records('$base/units'),
        widget.api.records('$base/monitoring-points'),
        if (widget.owner) widget.api.records('$base/join-requests'),
        if (widget.owner) widget.api.records('$base/tenancies'),
        if (widget.owner) widget.api.records('$base/join-codes'),
      ]);
      return {
        'property': property,
        'units': lists[0],
        'points': lists[1],
        if (widget.owner) 'requests': lists[2],
        if (widget.owner) 'tenancies': lists[3],
        if (widget.owner) 'codes': lists[4],
      };
    } finally {
      refreshing = false;
    }
  }

  void refresh() => setState(() {
    workspace = observeRequest(load());
  });
  Future<void> mutate(String method, String path, Data body) async {
    await perform(context, () => widget.api.request(method, path, body: body));
    if (mounted) {
      refresh();
    }
  }

  Future<void> edit(String kind, {Data? row, required List<Data> units}) async {
    final fields = await editFields(
      context,
      title: '${row == null ? 'Create' : 'Edit'} ${kind.replaceAll('_', ' ')}',
      kind: kind,
      row: row,
      units: units,
      api: widget.api,
    );
    if (fields == null || !mounted) {
      return;
    }
    final collection = switch (kind) {
      'property' => 'properties',
      'unit' => 'units',
      _ => 'monitoring-points',
    };
    await mutate(
      row == null ? 'POST' : 'PATCH',
      row == null ? '$base/$collection' : '$collection/${id(row)}',
      {...fields, if (row != null) 'expected_version': version(row)},
    );
  }

  Future<void> approve(
    Data request,
    List<Data> units,
    List<Data> points,
  ) async {
    final scopes = await showDialog<Data>(
      useRootNavigator: false,
      context: context,
      builder: (_) => ScopeDialog(units: units, points: points),
    );
    if (scopes != null && mounted) {
      await mutate('POST', 'join-requests/${id(request)}/approve', scopes);
    }
  }

  Future<void> end(Data lease) async {
    final reason = await confirm(
      context,
      'End tenancy?',
      'Access to this property and its approved resources will be revoked. Historical records remain.',
      reason: true,
    );
    if (reason != null && mounted) {
      await mutate('POST', 'tenancies/${id(lease)}/end', {
        'expected_version': version(lease),
        'reason': reason,
      });
    }
  }

  Future<void> invite() async {
    final row = await perform(
      context,
      () => widget.api.request('POST', '$base/join-codes', body: {}),
    );
    if (row == null || !mounted) {
      return;
    }
    refresh();
    await showDialog<void>(
      useRootNavigator: false,
      context: context,
      builder: (dialog) => AlertDialog(
        title: const Text('Invitation · shown once'),
        content: SizedBox(
          width: 440,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Valid for 24 hours. Share privately. A request still requires your approval.',
              ),
              const SizedBox(height: 12),
              SelectableText(value(row, 'code')),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () async {
              if (await confirm(
                        dialog,
                        'Copy private invitation?',
                        'This places a private one-time code on your clipboard. Share only with the intended Tenant.',
                      ) ==
                      null ||
                  !mounted) {
                return;
              }
              await Clipboard.setData(ClipboardData(text: value(row, 'code')));
            },
            child: const Text('Copy code'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialog),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  Future<void> detail(String kind, Data row) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => ResourceDetail(
          api: widget.api,
          kind: kind,
          resourceId: id(row),
          owner: widget.owner,
        ),
      ),
    );
    if (mounted) {
      refresh();
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Property workspace'),
      actions: [
        IconButton(
          onPressed: refresh,
          tooltip: 'Refresh workspace',
          icon: const Icon(Icons.refresh),
        ),
      ],
    ),
    // Keep navigation state outside asynchronous loading/error replacements.
    body: DefaultTabController(
      length: widget.owner ? 5 : 2,
      child: FutureBuilder<Map<String, Object>>(
        future: workspace,
        builder: (context, snapshot) {
          // Do not display stale snapshot.data during refresh, denial or revocation.
          if (snapshot.connectionState != ConnectionState.done) {
            return const LoadingView();
          }
          if (snapshot.hasError) {
            return ErrorView(
              message: failure(snapshot.error),
              onRetry: refresh,
            );
          }
          final data = snapshot.data!;
          final property = data['property']! as Data;
          final units = data['units']! as List<Data>;
          final points = data['points']! as List<Data>;
          final tabs = [
            'Units',
            'Monitoring points',
            if (widget.owner) ...['Requests', 'Tenancies', 'Invitations'],
          ];
          return Column(
            children: [
              Padding(
                padding: const EdgeInsets.all(12),
                child: Wrap(
                  spacing: 16,
                  runSpacing: 8,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Text(
                      value(property, 'name'),
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    Text(value(property, 'address')),
                    if (widget.owner)
                      TextButton(
                        onPressed: () =>
                            edit('property', row: property, units: units),
                        child: const Text('Edit property'),
                      ),
                  ],
                ),
              ),
              TabBar(
                isScrollable: true,
                tabs: tabs.map((t) => Tab(text: t)).toList(),
              ),
              Expanded(
                child: TabBarView(
                  children: [
                    recordList(
                      units,
                      'No authorized units.',
                      add: widget.owner
                          ? () => edit('unit', units: units)
                          : null,
                      addLabel: 'Create unit',
                      tile: (row) => recordCard(
                        value(row, 'name'),
                        value(row, 'description'),
                        [
                          TextButton(
                            onPressed: () => detail('units', row),
                            child: const Text('Unit details'),
                          ),
                          if (widget.owner)
                            TextButton(
                              onPressed: () =>
                                  edit('unit', row: row, units: units),
                              child: const Text('Edit unit'),
                            ),
                        ],
                      ),
                    ),
                    recordList(
                      points,
                      'No authorized monitoring points.',
                      add: widget.owner
                          ? () => edit('monitoring_point', units: units)
                          : null,
                      addLabel: 'Create monitoring point',
                      tile: (row) => recordCard(
                        value(row, 'name'),
                        '${row['prepaid_enabled'] == true ? 'Prepaid configured · financial features unavailable' : 'Monitoring only'}\nCoverage unverified · naming does not define physical coverage',
                        [
                          TextButton(
                            onPressed: () => detail('monitoring-points', row),
                            child: const Text('Point / device details'),
                          ),
                          if (widget.owner)
                            TextButton(
                              onPressed: () => edit(
                                'monitoring_point',
                                row: row,
                                units: units,
                              ),
                              child: const Text('Edit point'),
                            ),
                          if (widget.owner)
                            TextButton(
                              onPressed: () async {
                                await assignDevice(context, widget.api, row);
                                if (mounted) {
                                  refresh();
                                }
                              },
                              child: const Text('Assign / replace device'),
                            ),
                          if (widget.owner && row['active_binding_id'] != null)
                            TextButton(
                              onPressed: () async {
                                if (await confirm(
                                          context,
                                          'Unassign device?',
                                          'Assignment history will be retained.',
                                        ) !=
                                        null &&
                                    mounted) {
                                  await mutate(
                                    'POST',
                                    'monitoring-points/${id(row)}/device-bindings/end',
                                    {'expected_version': version(row)},
                                  );
                                }
                              },
                              child: const Text('Unassign'),
                            ),
                        ],
                      ),
                    ),
                    if (widget.owner)
                      recordList(
                        data['requests']! as List<Data>,
                        'No join requests.',
                        tile: (row) => recordCard(
                          'Tenant ${value(row, 'tenant_uid')}',
                          value(row, 'status'),
                          [
                            if (row['status'] == 'PENDING') ...[
                              TextButton(
                                onPressed: () => approve(row, units, points),
                                child: const Text('Approve scopes'),
                              ),
                              TextButton(
                                onPressed: () async {
                                  if (await confirm(
                                            context,
                                            'Reject request?',
                                            'This request will not grant access.',
                                          ) !=
                                          null &&
                                      mounted) {
                                    await mutate(
                                      'POST',
                                      'join-requests/${id(row)}/reject',
                                      {},
                                    );
                                  }
                                },
                                child: const Text('Reject'),
                              ),
                            ],
                          ],
                        ),
                      ),
                    if (widget.owner)
                      recordList(
                        data['tenancies']! as List<Data>,
                        'No tenancies.',
                        tile: (row) => recordCard(
                          'Tenant ${value(row, 'tenant_uid')}',
                          '${value(row, 'status')}\nUnits: ${scopeNames(row['unit_ids'], units)}\nMonitoring points: ${scopeNames(row['monitoring_point_ids'], points)}',
                          [
                            if (row['status'] == 'ACTIVE')
                              TextButton(
                                onPressed: () => end(row),
                                child: const Text('End tenancy'),
                              ),
                          ],
                        ),
                      ),
                    if (widget.owner)
                      recordList(
                        data['codes']! as List<Data>,
                        'No invitations.',
                        add: invite,
                        addLabel: 'Create invitation',
                        tile: (row) => recordCard(
                          'Invitation ${id(row).substring(0, 8)}',
                          '${value(row, 'status')} · expires ${formatMyt(row['expires_at'])}',
                          [
                            if (row['status'] == 'ACTIVE')
                              TextButton(
                                onPressed: () => mutate(
                                  'POST',
                                  '$base/join-codes/${id(row)}/revoke',
                                  {'expected_version': version(row)},
                                ),
                                child: const Text('Revoke code'),
                              ),
                          ],
                        ),
                      ),
                  ],
                ),
              ),
            ],
          );
        },
      ),
    ),
  );
}

String scopeNames(Object? ids, List<Data> rows) => (ids as List)
    .map(
      (key) =>
          rows
              .where((row) => id(row) == key)
              .map((row) => value(row, 'name'))
              .firstOrNull ??
          key.toString(),
    )
    .join(', ');

Widget recordCard(String title, String subtitle, List<Widget> actions) => Card(
  child: Padding(
    padding: const EdgeInsets.all(16),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 6),
        Text(subtitle),
        if (actions.isNotEmpty) Wrap(spacing: 8, children: actions),
      ],
    ),
  ),
);
Widget recordList(
  List<Data> rows,
  String empty, {
  required Widget Function(Data) tile,
  VoidCallback? add,
  String addLabel = 'Create',
}) => ListView(
  padding: const EdgeInsets.all(12),
  children: [
    if (add != null)
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton(onPressed: add, child: Text(addLabel)),
      ),
    if (rows.isEmpty)
      Padding(padding: const EdgeInsets.all(20), child: Text(empty)),
    ...rows.map(
      (row) =>
          Padding(padding: const EdgeInsets.only(top: 12), child: tile(row)),
    ),
  ],
);

Future<Data?> perform(
  BuildContext context,
  Future<Data> Function() action,
) async {
  try {
    return await action();
  } on Exception catch (error) {
    if (context.mounted) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(failure(error))));
    }
    return null;
  }
}

Future<String?> confirm(
  BuildContext context,
  String title,
  String message, {
  bool reason = false,
}) async {
  String text = '';
  return showDialog<String>(
    useRootNavigator: false,
    context: context,
    builder: (dialog) => AlertDialog(
      title: Text(title),
      content: SizedBox(
        width: 440,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(message),
            if (reason)
              TextField(
                maxLength: 500,
                onChanged: (s) => text = s,
                decoration: const InputDecoration(
                  labelText: 'Reason (optional)',
                ),
              ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(dialog),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(dialog, text.trim()),
          child: const Text('Confirm'),
        ),
      ],
    ),
  );
}

Future<Data?> editFields(
  BuildContext context, {
  required String title,
  required String kind,
  Data? row,
  List<Data> units = const [],
  ApiClient? api,
}) => showDialog<Data>(
  useRootNavigator: false,
  context: context,
  builder: (_) =>
      EditDialog(title: title, kind: kind, row: row, units: units, api: api),
);

class EditDialog extends StatefulWidget {
  const EditDialog({
    required this.title,
    required this.kind,
    this.row,
    required this.units,
    this.api,
    super.key,
  });
  final String title, kind;
  final ApiClient? api;
  final Data? row;
  final List<Data> units;
  @override
  State<EditDialog> createState() => _EditDialogState();
}

class _EditDialogState extends State<EditDialog> {
  final form = GlobalKey<FormState>();
  late TextEditingController name, description, address;
  String? unitId;
  bool prepaid = false;
  @override
  void initState() {
    super.initState();
    final row = widget.row ?? {};
    name = TextEditingController(text: value(row, 'name'));
    description = TextEditingController(text: value(row, 'description'));
    address = TextEditingController(text: value(row, 'address'));
    unitId = row['unit_id'] as String?;
    prepaid = row['prepaid_enabled'] == true;
  }

  @override
  void dispose() {
    name.dispose();
    description.dispose();
    address.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: Text(widget.title),
    content: SizedBox(
      width: 480,
      child: SingleChildScrollView(
        child: Form(
          key: form,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextFormField(
                controller: name,
                maxLength: 120,
                decoration: const InputDecoration(labelText: 'Name'),
                validator: (s) =>
                    s == null || s.trim().isEmpty ? 'Enter a name.' : null,
              ),
              if (widget.kind == 'property')
                TextFormField(
                  controller: address,
                  maxLength: 500,
                  decoration: const InputDecoration(labelText: 'Address'),
                ),
              if (widget.kind != 'device')
                TextFormField(
                  controller: description,
                  maxLength: 500,
                  decoration: const InputDecoration(labelText: 'Description'),
                ),
              if (widget.kind == 'monitoring_point') ...[
                DropdownButtonFormField<String>(
                  initialValue: unitId ?? '',
                  isExpanded: true,
                  decoration: const InputDecoration(
                    labelText: 'Rental unit (optional)',
                  ),
                  items: [
                    const DropdownMenuItem(
                      value: '',
                      child: Text('No unit association'),
                    ),
                    ...widget.units.map(
                      (row) => DropdownMenuItem(
                        value: id(row),
                        child: Text(value(row, 'name')),
                      ),
                    ),
                  ],
                  onChanged: (s) => setState(() => unitId = s == '' ? null : s),
                ),
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  value: prepaid,
                  onChanged: (v) => setState(() => prepaid = v ?? false),
                  title: const Text('Prepaid enabled (configuration only)'),
                ),
                const Text(
                  'Changing prepaid may be rejected while credit exists. Wallets are unavailable in Staging; Local wallets use simulated credit. Deductions and power control are unavailable. Physical coverage remains unverified.',
                ),
              ],
            ],
          ),
        ),
      ),
    ),
    actions: [
      if (widget.kind == 'property' && widget.row != null && widget.api != null)
        OutlinedButton.icon(
          style: OutlinedButton.styleFrom(
            foregroundColor: Theme.of(context).colorScheme.error,
          ),
          icon: const Icon(Icons.delete_outline),
          label: const Text('Delete property'),
          onPressed: () async {
            final confirmed = await confirm(
              context,
              'Delete property?',
              'Check deletion restrictions for "${value(widget.row!, 'name')}"? Nothing will be removed.',
            );
            if (confirmed == null || !context.mounted) return;
            await showDialog<void>(
              context: context,
              useRootNavigator: false,
              builder: (_) => PropertyDeletionReview(
                api: widget.api!,
                property: widget.row!,
              ),
            );
          },
        ),
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Cancel'),
      ),
      FilledButton(
        onPressed: () {
          if (!form.currentState!.validate()) {
            return;
          }
          Navigator.pop(context, <String, Object?>{
            'name': name.text.trim(),
            if (widget.kind != 'device') 'description': description.text.trim(),
            if (widget.kind == 'property') 'address': address.text.trim(),
            if (widget.kind == 'monitoring_point') ...{
              'unit_id': unitId,
              'prepaid_enabled': prepaid,
            },
          });
        },
        child: const Text('Save'),
      ),
    ],
  );
}

class ScopeDialog extends StatefulWidget {
  const ScopeDialog({required this.units, required this.points, super.key});
  final List<Data> units, points;
  @override
  State<ScopeDialog> createState() => _ScopeDialogState();
}

class _ScopeDialogState extends State<ScopeDialog> {
  final units = <String>{}, points = <String>{};
  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Approve exact access scope'),
    content: SizedBox(
      width: 480,
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Property access is granted. Select each unit and monitoring point explicitly. Unit access does not imply monitoring access. Maximum 50 of each.',
            ),
            const Text('Units'),
            ...widget.units.map(
              (row) => CheckboxListTile(
                value: units.contains(id(row)),
                title: Text(value(row, 'name')),
                onChanged: (v) => setState(
                  () => v == true ? units.add(id(row)) : units.remove(id(row)),
                ),
              ),
            ),
            const Text('Monitoring points'),
            ...widget.points.map(
              (row) => CheckboxListTile(
                value: points.contains(id(row)),
                title: Text(value(row, 'name')),
                onChanged: (v) => setState(
                  () =>
                      v == true ? points.add(id(row)) : points.remove(id(row)),
                ),
              ),
            ),
          ],
        ),
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Cancel'),
      ),
      FilledButton(
        onPressed: units.length > 50 || points.length > 50
            ? null
            : () => Navigator.pop(context, <String, Object?>{
                'unit_ids': units.toList(),
                'monitoring_point_ids': points.toList(),
              }),
        child: const Text('Approve'),
      ),
    ],
  );
}

class JoinPage extends StatefulWidget {
  const JoinPage({required this.api, this.consumer = false, super.key});
  final ApiClient api;
  final bool consumer;
  @override
  State<JoinPage> createState() => _JoinPageState();
}

class _JoinPageState extends State<JoinPage> {
  final code = TextEditingController();
  late Future<List<Data>> requests;
  bool busy = false;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  @override
  void dispose() {
    code.dispose();
    super.dispose();
  }

  void refresh() => setState(() {
    requests = observeRequest(widget.api.records('join-requests'));
  });
  Future<void> submit() async {
    if (code.text.trim().length < 32 || code.text.trim().length > 64) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Enter the full invitation code.')),
      );
      return;
    }
    setState(() {
      busy = true;
    });
    await perform(
      context,
      () => widget.api.request(
        'POST',
        'join-requests',
        body: {'code': code.text.trim()},
      ),
    );
    if (mounted) {
      code.clear();
      setState(() {
        busy = false;
      });
      refresh();
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Text(
        widget.consumer ? 'Join Property' : 'Join property / requests',
      ),
      actions: [
        IconButton(
          onPressed: refresh,
          icon: const Icon(Icons.refresh),
          tooltip: 'Refresh requests',
        ),
      ],
    ),
    body: Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            children: [
              TextField(
                controller: code,
                obscureText: true,
                enableSuggestions: false,
                autocorrect: false,
                maxLength: 64,
                decoration: const InputDecoration(
                  labelText: 'Private invitation code',
                ),
              ),
              Text(
                widget.consumer
                    ? 'Submitting does not grant access. Your Owner must approve your Property request.'
                    : 'Submitting does not grant access. The Owner selects your scope when approving.',
              ),
              FilledButton(
                onPressed: busy ? null : submit,
                child: const Text('Submit join request'),
              ),
            ],
          ),
        ),
        Expanded(
          child: FutureBuilder<List<Data>>(
            future: requests,
            builder: (context, snapshot) {
              if (snapshot.connectionState != ConnectionState.done) {
                return const LoadingView();
              }
              if (snapshot.hasError) {
                return ErrorView(
                  message: failure(snapshot.error),
                  onRetry: refresh,
                );
              }
              return recordList(
                snapshot.data!,
                'No join requests.',
                tile: (row) => recordCard(
                  widget.consumer
                      ? 'Property request'
                      : 'Request ${id(row).substring(0, 8)}',
                  widget.consumer
                      ? '${statusLabel(row['status'])}. Current Property access is checked separately.'
                      : '${value(row, 'status')}\nProperty reference: ${value(row, 'property_id')}\nApproval evidence does not guarantee a tenancy is still active. Refresh authorized properties.',
                  [],
                ),
              );
            },
          ),
        ),
      ],
    ),
  );
}

class DeviceCatalog extends StatefulWidget {
  const DeviceCatalog({required this.api, super.key});
  final ApiClient api;
  @override
  State<DeviceCatalog> createState() => _DeviceCatalogState();
}

class _DeviceCatalogState extends State<DeviceCatalog> {
  late Future<List<Data>> devices;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    devices = observeRequest(widget.api.records('devices'));
  });
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Logical devices'),
      actions: [
        IconButton(
          onPressed: refresh,
          icon: const Icon(Icons.refresh),
          tooltip: 'Refresh devices',
        ),
      ],
    ),
    body: Column(
      children: [
        const Padding(
          padding: EdgeInsets.all(16),
          child: Text(
            'Local test identities only. Provision with the documented operator script. Device enrollment, live readings and physical control are not implemented.',
          ),
        ),
        Expanded(
          child: FutureBuilder<List<Data>>(
            future: devices,
            builder: (context, snapshot) {
              if (snapshot.connectionState != ConnectionState.done) {
                return const LoadingView();
              }
              if (snapshot.hasError) {
                return ErrorView(
                  message: failure(snapshot.error),
                  onRetry: refresh,
                );
              }
              return recordList(
                snapshot.data!,
                'No provisioned devices.',
                tile: (row) => recordCard(
                  value(row, 'name'),
                  '${value(row, 'provisioning_status')} · physical control unavailable\n${row['active_binding_id'] == null ? 'Unassigned' : 'Assigned'}\n${id(row)}',
                  [
                    TextButton(
                      onPressed: () async {
                        final fields = await editFields(
                          context,
                          title: 'Rename device',
                          kind: 'device',
                          row: row,
                        );
                        if (fields == null || !context.mounted) {
                          return;
                        }
                        await perform(
                          context,
                          () => widget.api.request(
                            'PATCH',
                            'devices/${id(row)}',
                            body: {...fields, 'expected_version': version(row)},
                          ),
                        );
                        if (mounted) {
                          refresh();
                        }
                      },
                      child: const Text('Rename'),
                    ),
                  ],
                ),
              );
            },
          ),
        ),
      ],
    ),
  );
}

Future<void> assignDevice(
  BuildContext context,
  ApiClient api,
  Data point,
) async {
  List<Data> devices;
  try {
    devices = await api.records('devices');
  } on Exception catch (e) {
    if (context.mounted) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(failure(e))));
    }
    return;
  }
  if (!context.mounted) {
    return;
  }
  final available = devices
      .where((row) => row['active_binding_id'] == null)
      .toList();
  final selected = await showDialog<String>(
    useRootNavigator: false,
    context: context,
    builder: (dialog) => SimpleDialog(
      title: const Text('Assign / replace logical device'),
      children: [
        const Padding(
          padding: EdgeInsets.all(16),
          child: Text(
            'Replacement preserves the monitoring point and assignment history. No physical installation or switching is performed.',
          ),
        ),
        if (available.isEmpty)
          const Padding(
            padding: EdgeInsets.all(16),
            child: Text(
              'No unassigned local devices. Provision one with the operator script.',
            ),
          ),
        ...available.map(
          (row) => SimpleDialogOption(
            onPressed: () => Navigator.pop(dialog, id(row)),
            child: Text(value(row, 'name')),
          ),
        ),
      ],
    ),
  );
  if (selected != null && context.mounted) {
    await perform(
      context,
      () => api.request(
        'POST',
        'monitoring-points/${id(point)}/device-bindings',
        body: {'device_id': selected, 'expected_version': version(point)},
      ),
    );
  }
}

class ResourceDetail extends StatefulWidget {
  const ResourceDetail({
    required this.api,
    required this.kind,
    required this.resourceId,
    required this.owner,
    super.key,
  });
  final ApiClient api;
  final String kind, resourceId;
  final bool owner;
  @override
  State<ResourceDetail> createState() => _ResourceDetailState();
}

class _ResourceDetailState extends State<ResourceDetail> {
  late Future<List<Data>> data;
  Timer? timer;
  String get path => '${widget.kind}/${widget.resourceId}';
  @override
  void initState() {
    super.initState();
    refresh();
    timer = Timer.periodic(const Duration(seconds: 30), (_) {
      if (mounted) {
        refresh();
      }
    });
  }

  @override
  void dispose() {
    timer?.cancel();
    super.dispose();
  }

  Future<List<Data>> load() async {
    final row = await widget.api.request('GET', path);
    if (widget.kind == 'units') {
      return [
        row,
        ...(widget.owner
            ? await widget.api.records('$path/tenancies')
            : <Data>[]),
      ];
    }
    final bindings = await widget.api.records('$path/device-bindings');
    final active = bindings
        .where((binding) => binding['status'] == 'ACTIVE')
        .firstOrNull;
    final device = active == null
        ? <String, Object?>{}
        : await widget.api.request(
            'GET',
            'devices/${value(active, 'device_id')}',
          );
    return [row, device, ...bindings];
  }

  void refresh() => setState(() {
    data = observeRequest(load());
  });
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Resource details'),
      actions: [
        IconButton(
          onPressed: refresh,
          icon: const Icon(Icons.refresh),
          tooltip: 'Refresh details',
        ),
      ],
    ),
    body: FutureBuilder<List<Data>>(
      future: data,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const LoadingView();
        }
        if (snapshot.hasError) {
          return ErrorView(message: failure(snapshot.error), onRetry: refresh);
        }
        final rows = snapshot.data!, row = rows.first;
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            recordCard(
              value(row, 'name'),
              '${value(row, 'description')}\nReference: ${id(row)}',
              [],
            ),
            if (widget.kind == 'units')
              ...rows
                  .skip(1)
                  .map(
                    (lease) => recordCard(
                      'Tenant ${value(lease, 'tenant_uid')}',
                      value(lease, 'status'),
                      [],
                    ),
                  ),
            if (widget.kind == 'monitoring-points') ...[
              FilledButton.icon(
                onPressed: () => Navigator.of(context).push<void>(
                  MaterialPageRoute(
                    builder: (_) => MonitoringPage(
                      api: widget.api,
                      pointId: widget.resourceId,
                    ),
                  ),
                ),
                icon: const Icon(Icons.monitor_heart_outlined),
                label: const Text('Live monitoring / usage'),
              ),
              const SizedBox(height: 8),
              FilledButton.icon(
                onPressed: () => Navigator.of(context).push<void>(
                  MaterialPageRoute(
                    builder: (_) => PricingPage(
                      api: widget.api,
                      pointId: widget.resourceId,
                      owner: widget.owner,
                    ),
                  ),
                ),
                icon: const Icon(Icons.calculate_outlined),
                label: const Text('Pricing / estimated cost'),
              ),
              const Text(
                'Coverage unverified. Per-point simulation monitoring is available.',
              ),
              recordCard(
                'Current logical device',
                rows[1].isEmpty
                    ? 'No device assigned.'
                    : '${value(rows[1], 'name')}\n${id(rows[1])}\nLOCAL_TEST_ONLY · physical control unavailable',
                [],
              ),
              Text(widget.owner ? 'Assignment history' : 'Current assignment'),
              ...rows
                  .skip(2)
                  .map(
                    (binding) => recordCard(
                      value(binding, 'status'),
                      '${value(binding, 'device_id')}\nFrom ${formatMyt(binding['valid_from'])}\nTo ${binding['valid_to'] == null ? 'Active' : formatMyt(binding['valid_to'])}',
                      [],
                    ),
                  ),
            ],
          ],
        );
      },
    ),
  );
}
