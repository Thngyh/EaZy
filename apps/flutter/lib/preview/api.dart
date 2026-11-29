import 'package:http/http.dart' as http;

import '../core/api_client.dart';
import 'data.dart';
import 'environment.dart';
import 'identity.dart';

/// Tripwire, not a networking mock: it has no real client/delegate/socket.
final class PreviewDenyTransport extends http.BaseClient {
  int attempts = 0;
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    attempts++;
    throw StateError('Preview transport is permanently disabled.');
  }
}

/// Explicit local protocol implementation. Every unknown route fails closed.
final class PreviewApiClient extends ApiClient {
  factory PreviewApiClient(
    PreviewIdentityGateway identity,
    PreviewData data, {
    PreviewDenyTransport? transport,
  }) => PreviewApiClient._(identity, data, transport ?? PreviewDenyTransport());
  PreviewApiClient._(this.previewIdentity, this.data, this.tripwire)
    : super(PreviewEnvironment(), previewIdentity, client: tripwire);
  final PreviewIdentityGateway previewIdentity;
  final PreviewData data;
  final PreviewDenyTransport tripwire;
  final calls = <String>[];
  String get uid => previewIdentity.uid ?? '';
  bool get owner => previewIdentity.persona == PreviewPersona.owner;

  Never deny([
    String message = 'This operation is disabled in the static demonstration.',
  ]) => throw ApiFailure(message, status: 403, code: 'SIMULATION_DISABLED');
  Never absent() => throw const ApiFailure(
    'No matching resource in this demo persona scope.',
    status: 404,
    code: 'PREVIEW_ROUTE_UNAVAILABLE',
  );
  void requireOwner() {
    if (!owner) deny('Only the demo Owner can edit this in-memory fixture.');
  }

  List<PreviewRecord> get leases => data
      .all('tenancies')
      .where((r) => r['tenant_uid'] == uid && r['status'] == 'ACTIVE')
      .toList();
  bool allowed(String collection, PreviewRecord row) {
    if (owner) return row['owner_uid'] == uid;
    if (collection == 'tenancies' || collection == 'joinRequests') {
      return row['tenant_uid'] == uid;
    }
    if (collection == 'properties') {
      return leases.any((r) => r['property_id'] == row['id']);
    }
    if (collection == 'units') {
      return leases.any(
        (r) =>
            r['property_id'] == row['property_id'] &&
            (r['unit_ids'] as List).contains(row['id']),
      );
    }
    if (collection == 'monitoringPoints') {
      return leases.any(
        (r) =>
            r['property_id'] == row['property_id'] &&
            (r['monitoring_point_ids'] as List).contains(row['id']),
      );
    }
    if (collection == 'deviceBindings') {
      final point = data.get(
        'monitoringPoints',
        row['monitoring_point_id']! as String,
      );
      return point != null && allowed('monitoringPoints', point);
    }
    if (collection == 'devices') {
      return data
          .all('deviceBindings')
          .any(
            (b) => b['device_id'] == row['id'] && allowed('deviceBindings', b),
          );
    }
    return false;
  }

  PreviewRecord resource(String collection, String id) {
    final row = data.get(collection, id);
    if (row == null || !allowed(collection, row)) absent();
    return row;
  }

  PreviewRecord fixturePage(
    List<PreviewRecord> rows,
    Map<String, String>? query,
  ) {
    final limit = int.tryParse(query?['limit'] ?? '50');
    if (limit == null || limit < 1 || limit > 50) invalid();
    rows.sort((a, b) => (a['id']! as String).compareTo(b['id']! as String));
    final cursor = query?['cursor'];
    final selected = rows
        .where(
          (r) => cursor == null || (r['id']! as String).compareTo(cursor) > 0,
        )
        .toList();
    return {
      'items': selected.take(limit).toList(),
      'next_cursor': selected.length > limit ? selected[limit - 1]['id'] : null,
    };
  }

  Never invalid() => throw const ApiFailure(
    'Check the demonstration input.',
    status: 422,
    code: 'INVALID_REQUEST',
  );
  void version(PreviewRecord row, PreviewRecord body) {
    if (body['expected_version'] is! int ||
        body['expected_version'] != row['version']) {
      throw const ApiFailure(
        'The demo record changed; refresh it.',
        status: 409,
        code: 'STALE_VERSION',
      );
    }
  }

  @override
  Future<String> health() async =>
      'Static Preview · in-memory fixtures only · no services';

  @override
  Future<PreviewRecord> request(
    String method,
    String path, {
    PreviewRecord? body,
    Map<String, String>? query,
    bool authenticated = true,
  }) async {
    if (calls.length < 500) calls.add('$method $path');
    if (previewIdentity.persona == null) {
      deny('Select a demonstration persona first.');
    }
    if (!{'GET', 'POST', 'PATCH'}.contains(method) ||
        path.contains(RegExp(r'[:?#\\]')) ||
        path.split('/').any((p) => p.isEmpty || p == '.' || p == '..')) {
      absent();
    }
    if (RegExp(r'^(wallets|financial|admin|account|auth|device)(/|$)')
        .hasMatch(path)) {
      deny();
    }
    final value = _dispatch(method, path, body ?? {}, query);
    // Return copies: a widget cannot mutate shared fixtures through a response reference.
    return previewCopy(value);
  }

  PreviewRecord _dispatch(
    String method,
    String path,
    PreviewRecord body,
    Map<String, String>? query,
  ) {
    final p = path.split('/');
    if (method == 'GET' && path == 'me') {
      return {'uid': uid, 'role': owner ? 'OWNER' : 'TENANT'};
    }
    const kinds = {
      'properties': 'properties',
      'units': 'units',
      'monitoring-points': 'monitoringPoints',
      'devices': 'devices',
      'tenancies': 'tenancies',
      'join-requests': 'joinRequests',
    };
    if (method == 'GET' &&
        p.length == 1 &&
        {
          'properties',
          'devices',
          'tenancies',
          'join-requests',
        }.contains(path)) {
      final c = kinds[path]!;
      return fixturePage(
        data
            .all(c)
            .where(
              (r) =>
                  allowed(c, r) &&
                  (c != 'tenancies' || r['status'] == 'ACTIVE'),
            )
            .toList(),
        query,
      );
    }
    if (p.length == 2 && kinds.containsKey(p[0])) {
      final c = kinds[p[0]]!;
      final original = resource(c, p[1]);
      final row = previewCopy(original);
      if (method == 'GET') return row;
      if (method == 'PATCH' &&
          {'properties', 'units', 'monitoring-points'}.contains(p[0])) {
        requireOwner();
        version(row, body);
        final allowedFields = p[0] == 'properties'
            ? {'name', 'address', 'description', 'expected_version'}
            : p[0] == 'units'
            ? {'name', 'description', 'expected_version'}
            : {
                'name',
                'description',
                'unit_id',
                'prepaid_enabled',
                'expected_version',
              };
        if (body.keys.any((k) => !allowedFields.contains(k)) ||
            body['prepaid_enabled'] == true) {
          invalid();
        }
        for (final field in ['name', 'address', 'description']) {
          if (body.containsKey(field)) {
            final text = body[field];
            if (text is! String ||
                text.length > (field == 'name' ? 120 : 500) ||
                (field == 'name' && text.trim().isEmpty) ||
                RegExp(r'[\x00-\x1f\x7f]').hasMatch(text)) {
              invalid();
            }
            row[field] = text;
          }
        }
        if (body.containsKey('unit_id')) {
          final unit = body['unit_id'];
          if (unit != null &&
              resource('units', unit.toString())['property_id'] !=
                  row['property_id']) {
            invalid();
          }
          row['unit_id'] = unit;
        }
        row['version'] = (row['version']! as int) + 1;
        row['updated_at'] = data.stamp;
        data.put(c, row);
        return row;
      }
    }
    if (p.length == 3 && p[0] == 'properties') {
      resource('properties', p[1]);
      final collection = switch (p[2]) {
        'units' => 'units',
        'monitoring-points' => 'monitoringPoints',
        'join-requests' => 'joinRequests',
        'tenancies' => 'tenancies',
        'join-codes' => 'joinCodes',
        _ => null,
      };
      if (collection == null) absent();
      if (method == 'GET') {
        if ({'joinRequests', 'tenancies', 'joinCodes'}.contains(collection)) {
          requireOwner();
        }
        return fixturePage(
          data
              .all(collection)
              .where(
                (r) =>
                    r['property_id'] == p[1] &&
                    (owner || allowed(collection, r)),
              )
              .toList(),
          query,
        );
      }
      if (method == 'POST' &&
          {'units', 'monitoringPoints'}.contains(collection)) {
        requireOwner();
        return create(collection, body, property: p[1]);
      }
      if (method == 'POST' && collection == 'joinCodes') {
        requireOwner();
        final hours = body['valid_hours'] ?? 24;
        if (hours is! int ||
            hours < 1 ||
            hours > 168 ||
            body.keys.any((k) => k != 'valid_hours')) {
          invalid();
        }
        if (data.all('joinCodes').length >= 50) {
          deny('Reset demo data to clear invitations.');
        }
        final row = {
          ...data.entity(0),
          'id': data.nextId(),
          'property_id': p[1],
          'status': 'ACTIVE',
          'expires_at': data.anchor
              .add(Duration(hours: hours))
              .toIso8601String(),
        };
        data.put('joinCodes', row);
        final code = 'PREVIEW-${row['id']}-PUBLIC';
        data.inviteCodes[code] = row['id']! as String;
        return {...row, 'code': code};
      }
    }
    if (method == 'POST' && path == 'properties') {
      requireOwner();
      return create('properties', body);
    }
    if (method == 'GET' &&
        p.length == 3 &&
        p[0] == 'units' &&
        p[2] == 'tenancies') {
      final unit = resource('units', p[1]);
      requireOwner();
      return fixturePage(
        data
            .all('tenancies')
            .where(
              (r) =>
                  r['property_id'] == unit['property_id'] &&
                  (r['unit_ids'] as List).contains(unit['id']),
            )
            .toList(),
        query,
      );
    }
    if (p.length >= 3 && p[0] == 'monitoring-points') {
      final point = resource('monitoringPoints', p[1]);
      if (p.length == 3 && method == 'GET') {
        switch (p[2]) {
          case 'live':
            return data.live(point);
          case 'usage':
            return usage(point, query);
          case 'pricing':
            return data.pricing(p[1]);
          case 'alert-rules':
            return data.rules(p[1]);
          case 'alerts':
            return fixturePage(data.alerts(p[1]), query);
          case 'device-bindings':
            return fixturePage(
              data
                  .all('deviceBindings')
                  .where((r) => r['monitoring_point_id'] == p[1])
                  .toList(),
              query,
            );
        }
      }
      if (method == 'GET' &&
          p.length == 4 &&
          p[2] == 'billing' &&
          p[3] == 'preview') {
        final period = query?['period'] ?? data.month;
        if (!RegExp(r'^[0-9]{4}-(0[1-9]|1[0-2])$').hasMatch(period)) invalid();
        return data.cost(point, period);
      }
      if (method == 'POST' &&
          p.length == 4 &&
          p[2] == 'alerts' &&
          p[3] == 'evaluate') {
        if (body.isNotEmpty) invalid();
        // Scenarios contain precomputed detections. No monitoring worker runs in Preview.
        return {
          'monitoring_point_id': p[1],
          'created': <Object?>[],
          'evidence_status': 'PREVIEW_PRECOMPUTED',
          'evaluated_at': data.stamp,
          'samples_examined': 0,
          'sample_limit': 128,
          'delivery': 'IN_APP_ONLY',
        };
      }
      // Pricing/rule/device changes are deliberately unavailable in the static walkthrough.
      if (method != 'GET') {
        deny(
          'Static Preview does not save pricing/rules or issue device commands.',
        );
      }
    }
    if (method == 'POST' && path == 'join-requests') {
      if (owner || body['code'] is! String || body.length != 1) invalid();
      final id = data.inviteCodes[body['code']];
      final code = id == null ? null : data.get('joinCodes', id);
      if (code == null ||
          code['status'] != 'ACTIVE' ||
          !DateTime.parse(code['expires_at']! as String).isAfter(data.anchor)) {
        invalid();
      }
      final pending = data
          .all('joinRequests')
          .where(
            (r) =>
                r['tenant_uid'] == uid &&
                r['property_id'] == code['property_id'] &&
                r['status'] == 'PENDING',
          )
          .firstOrNull;
      if (pending != null) return pending;
      final row = {
        ...data.entity(0),
        'id': data.nextId(),
        'property_id': code['property_id'],
        'tenant_uid': uid,
        'status': 'PENDING',
        'tenancy_id': null,
      };
      data.put('joinRequests', row);
      return row;
    }
    if (method == 'POST' &&
        p.length == 3 &&
        p[0] == 'join-requests' &&
        {'approve', 'reject'}.contains(p[2])) {
      requireOwner();
      final row = resource('joinRequests', p[1]);
      if (row['status'] != 'PENDING') invalid();
      if (p[2] == 'reject') {
        if (body.isNotEmpty) invalid();
        row['status'] = 'REJECTED';
        row['version'] = (row['version']! as int) + 1;
        row['updated_at'] = data.stamp;
        return row;
      }
      if (body.keys.any(
        (k) => !{'unit_ids', 'monitoring_point_ids'}.contains(k),
      )) {
        invalid();
      }
      final units = ids(
        body['unit_ids'] ?? [],
        'units',
        row['property_id']! as String,
      );
      final points = ids(
        body['monitoring_point_ids'] ?? [],
        'monitoringPoints',
        row['property_id']! as String,
      );
      final lease = {
        ...data.entity(0),
        'id': data.nextId(),
        'property_id': row['property_id'],
        'tenant_uid': row['tenant_uid'],
        'status': 'ACTIVE',
        'unit_ids': units,
        'monitoring_point_ids': points,
        'auth_version': 1,
        'ended_at': null,
      };
      data.put('tenancies', lease);
      row['status'] = 'APPROVED';
      row['tenancy_id'] = lease['id'];
      row['version'] = (row['version']! as int) + 1;
      row['updated_at'] = data.stamp;
      return lease;
    }
    if (method == 'POST' &&
        p.length == 3 &&
        p[0] == 'tenancies' &&
        p[2] == 'end') {
      requireOwner();
      final row = resource('tenancies', p[1]);
      version(row, body);
      row['status'] = 'ENDED';
      row['ended_at'] = data.stamp;
      row['version'] = (row['version']! as int) + 1;
      row['auth_version'] = (row['auth_version']! as int) + 1;
      return row;
    }
    if (method == 'POST' &&
        p.length == 5 &&
        p[0] == 'properties' &&
        p[2] == 'join-codes' &&
        p[4] == 'revoke') {
      requireOwner();
      resource('properties', p[1]);
      final row = data.get('joinCodes', p[3]);
      if (row == null || row['property_id'] != p[1]) absent();
      version(row, body);
      row['status'] = 'REVOKED';
      row['version'] = (row['version']! as int) + 1;
      return row;
    }
    absent();
  }

  List<String> ids(Object? value, String collection, String property) {
    if (value is! List ||
        value.length > 50 ||
        value.any((v) => v is! String) ||
        value.toSet().length != value.length) {
      invalid();
    }
    final result = value.cast<String>();
    for (final id in result) {
      if (resource(collection, id)['property_id'] != property) invalid();
    }
    return result;
  }

  PreviewRecord create(
    String collection,
    PreviewRecord body, {
    String? property,
  }) {
    final name = body['name'];
    if (name is! String ||
        name.trim().isEmpty ||
        name.length > 120 ||
        RegExp(r'[\x00-\x1f\x7f]').hasMatch(name)) {
      invalid();
    }
    final fields = collection == 'properties'
        ? {'name', 'description', 'address'}
        : collection == 'units'
        ? {'name', 'description'}
        : {'name', 'description', 'unit_id', 'prepaid_enabled'};
    if (body.keys.any((k) => !fields.contains(k)) ||
        body['prepaid_enabled'] == true) {
      invalid();
    }
    for (final field in ['description', 'address']) {
      final text = body[field];
      if (text != null &&
          (text is! String ||
              text.length > 500 ||
              RegExp(r'[\x00-\x1f\x7f]').hasMatch(text))) {
        invalid();
      }
    }
    if (data.all(collection).length >= 50) {
      deny('Reset the Preview to clear its bounded in-memory demo state.');
    }
    if (body['unit_id'] != null &&
        resource('units', body['unit_id']!.toString())['property_id'] !=
            property) {
      invalid();
    }
    final row = {
      ...data.entity(0),
      'id': data.nextId(),
      'name': name.trim(),
      'description': body['description'] ?? '',
      if (collection == 'properties') ...{
        'address': body['address'] ?? '',
        'timezone': 'Asia/Kuala_Lumpur',
      } else
        'property_id': property,
      if (collection == 'monitoringPoints') ...{
        'unit_id': body['unit_id'],
        'prepaid_enabled': false,
        'active_binding_id': null,
        'coverage_status': 'UNVERIFIED',
      },
    };
    data.put(collection, row);
    return row;
  }

  PreviewRecord usage(PreviewRecord point, Map<String, String>? query) {
    final interval = query?['interval'] ?? 'day';
    if (!{'hour', 'day', 'month'}.contains(interval)) invalid();
    DateTime? timestamp(String name) {
      final text = query?[name];
      if (text == null) return null;
      final date = DateTime.tryParse(text);
      if (date == null || !date.isUtc || date.year < 1970 || date.year > 9998) {
        invalid();
      }
      return date;
    }

    final start =
        timestamp('start') ??
        data.anchor.subtract(
          Duration(
            days: interval == 'hour'
                ? 1
                : interval == 'day'
                ? 30
                : 365,
          ),
        );
    final end =
        timestamp('end') ??
        data.next(data.bin(data.anchor, interval), interval);
    final first = data.bin(start, interval),
        cursor = timestamp('cursor') ?? first;
    final limit = int.tryParse(query?['limit'] ?? '50');
    if (limit == null ||
        limit < 1 ||
        limit > 50 ||
        !end.isAfter(first) ||
        end.difference(first).inDays > 3660 ||
        cursor.isBefore(first) ||
        !cursor.isBefore(end) ||
        cursor != data.bin(cursor, interval)) {
      invalid();
    }
    final map = {
      for (final row in data.aggregates(point, interval))
        row['interval_start']: row,
    };
    var at = cursor;
    final rows = <PreviewRecord>[];
    for (var i = 0; i < limit && at.isBefore(end); i++) {
      if (map.containsKey(at.toIso8601String())) {
        rows.add(map[at.toIso8601String()]!);
      }
      at = data.next(at, interval);
    }
    return {
      'monitoring_point_id': point['id'],
      'interval': interval,
      'timezone': 'Asia/Kuala_Lumpur',
      'unit': 'kWh',
      'items': rows,
      'next_cursor': at.isBefore(end) ? at.toIso8601String() : null,
      'quality': 'PARTIAL_OR_UNKNOWN',
      'has_quarantined_epochs': false,
      'empty_intervals': 'UNKNOWN_NOT_ZERO',
      'safely_additive': false,
      'coverage_status': 'UNVERIFIED',
      'simulation': true,
    };
  }
}
