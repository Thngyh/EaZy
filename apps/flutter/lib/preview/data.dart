import 'dart:convert';

typedef PreviewRecord = Map<String, Object?>;

String previewId(int n) => n.toRadixString(16).padLeft(32, '0');
PreviewRecord previewCopy(PreviewRecord row) =>
    Map<String, Object?>.from(jsonDecode(jsonEncode(row)) as Map);

enum PreviewScenario { normal, abnormal, stale, empty }

/// Entirely invented, bounded fixtures. Relative timestamps share one session anchor.
/// No account export, saved login, Firebase configuration or random credential is used.
class PreviewData {
  PreviewData({DateTime? now, this.scenario = PreviewScenario.normal})
    : anchor = (now ?? DateTime.now()).toUtc() {
    reset();
  }
  final DateTime anchor;
  PreviewScenario scenario;
  final records = <String, Map<String, PreviewRecord>>{};
  final inviteCodes = <String, String>{};
  int sequence = 10000;
  static const ownerUid = 'preview-owner';
  static const tenantUid = 'preview-tenant';
  static const publicJoinCode = 'PREVIEW-PUBLIC-JOIN-CODE-000000001';
  String get stamp => anchor.toIso8601String();
  String get month => '${myt.year}-${myt.month.toString().padLeft(2, '0')}';
  DateTime get myt => anchor.add(const Duration(hours: 8));
  String nextId() => previewId(sequence++);
  PreviewRecord entity(int n) => {
    'id': previewId(n),
    'owner_uid': ownerUid,
    'version': 1,
    'created_at': stamp,
    'updated_at': stamp,
  };
  void put(String collection, PreviewRecord row) {
    (records[collection] ??= {})[row['id']! as String] = row;
  }

  List<PreviewRecord> all(String collection) =>
      records[collection]?.values.toList() ?? [];
  PreviewRecord? get(String collection, String key) =>
      records[collection]?[key];

  void reset() {
    records.clear();
    inviteCodes.clear();
    sequence = 10000;
    if (scenario == PreviewScenario.empty) return;
    for (final (n, name) in [
      (1, 'Demo Sunrise Residence'),
      (2, 'Demo Garden Studio'),
    ]) {
      put('properties', {
        ...entity(n),
        'name': name,
        'address': 'Invented residence, Malaysia',
        'description': 'Public synthetic demonstration',
        'timezone': 'Asia/Kuala_Lumpur',
      });
    }
    for (final (n, property, name) in [
      (11, 1, 'Room A'),
      (12, 1, 'Room B'),
      (13, 2, 'Studio'),
    ]) {
      put('units', {
        ...entity(n),
        'property_id': previewId(property),
        'name': name,
        'description': 'Synthetic room; no real tenancy',
      });
    }
    for (final (n, property, unit, name) in [
      (21, 1, 11, 'Room A demo meter'),
      (22, 1, 12, 'Owner-only common-area meter'),
      (23, 2, 13, 'Studio demo meter'),
    ]) {
      put('monitoringPoints', {
        ...entity(n),
        'property_id': previewId(property),
        'unit_id': previewId(unit),
        'name': name,
        'description': 'Simulated electricity; coverage unverified',
        'prepaid_enabled': false,
        'active_binding_id': previewId(n + 100),
        'coverage_status': 'UNVERIFIED',
      });
      put('devices', {
        ...entity(n + 200),
        'name': 'Virtual meter ${n - 20}',
        'provisioning_status': 'LOCAL_TEST_ONLY',
        'control_capable': false,
        'active_binding_id': previewId(n + 100),
      });
      put('deviceBindings', {
        ...entity(n + 100),
        'property_id': previewId(property),
        'monitoring_point_id': previewId(n),
        'device_id': previewId(n + 200),
        'status': 'ACTIVE',
        'valid_from': anchor
            .subtract(const Duration(days: 45))
            .toIso8601String(),
        'valid_to': null,
        'energy_epoch': previewId(n + 100),
      });
    }
    put('tenancies', {
      ...entity(31),
      'property_id': previewId(1),
      'tenant_uid': tenantUid,
      'status': 'ACTIVE',
      'unit_ids': [previewId(11)],
      'monitoring_point_ids': [previewId(21)],
      'auth_version': 1,
      'ended_at': null,
    });
    put('joinCodes', {
      ...entity(41),
      'property_id': previewId(2),
      'status': 'ACTIVE',
      'expires_at': anchor.add(const Duration(hours: 24)).toIso8601String(),
    });
    inviteCodes[publicJoinCode] = previewId(41);
    put('joinRequests', {
      ...entity(51),
      'property_id': previewId(2),
      'tenant_uid': tenantUid,
      'status': 'PENDING',
      'tenancy_id': null,
    });
  }

  PreviewRecord live(PreviewRecord point) {
    final key = point['id']! as String;
    final binding = get(
      'deviceBindings',
      point['active_binding_id']?.toString() ?? '',
    );
    final missing = binding == null || scenario == PreviewScenario.empty;
    final stale = scenario == PreviewScenario.stale;
    final at = anchor.subtract(Duration(seconds: stale ? 600 : 15));
    return {
      'monitoring_point_id': key,
      'name': point['name'],
      'device_label': binding == null
          ? null
          : get('devices', binding['device_id']! as String)?['name'],
      'active_binding_id': point['active_binding_id'],
      'latest': missing
          ? null
          : {
              'id': previewId(500),
              'monitoring_point_id': key,
              'device_id': binding['device_id'],
              'binding_id': binding['id'],
              'energy_epoch': binding['energy_epoch'],
              'sequence': 45,
              'measured_at': at.toIso8601String(),
              'received_at': at.toIso8601String(),
              'voltage_v': '240',
              'current_a': scenario == PreviewScenario.abnormal ? '20' : '3',
              'power_w': scenario == PreviewScenario.abnormal ? '4800' : '720',
              'cumulative_kwh': '620.750',
              'quality': 'ACCEPTED',
              'flags': stale ? <String>['STALE'] : <String>[],
              'provenance': 'LOCAL_SIMULATOR',
              'units': 'V,A,W,kWh',
            },
      'freshness': missing
          ? 'UNKNOWN'
          : stale
          ? 'STALE'
          : 'FRESH',
      'age_seconds': missing
          ? null
          : stale
          ? 600
          : 15,
      'quality': missing ? 'UNKNOWN' : 'ACCEPTED',
      'projection_status': missing ? 'UNKNOWN' : 'SYNCED',
      'supply_state': 'UNKNOWN',
      'coverage_status': 'UNVERIFIED',
      'safely_additive': false,
      'simulation': true,
      'server_at': stamp,
    };
  }

  /// Exact observed partial daily values in milli-kWh, with deliberately missing bins.
  Map<DateTime, int> get daily => {
    for (var i = 0; i < 28; i++)
      if (i != 3 && i != 10 && i != 19)
        DateTime.utc(
              myt.year,
              myt.month,
              myt.day,
            ).subtract(Duration(days: i)).subtract(const Duration(hours: 8)):
            750 + (i % 6) * 125,
  };
  String kwh(int milli) =>
      '${milli ~/ 1000}.${(milli % 1000).toString().padLeft(3, '0')}';
  DateTime bin(DateTime value, String interval) {
    final local = value.toUtc().add(const Duration(hours: 8));
    return DateTime.utc(
      local.year,
      local.month,
      interval == 'month' ? 1 : local.day,
      interval == 'hour' ? local.hour : 0,
    ).subtract(const Duration(hours: 8));
  }

  DateTime next(DateTime start, String interval) {
    if (interval == 'month') {
      final local = start.add(const Duration(hours: 8));
      return DateTime.utc(
        local.year,
        local.month + 1,
      ).subtract(const Duration(hours: 8));
    }
    return start.add(Duration(hours: interval == 'hour' ? 1 : 24));
  }

  List<PreviewRecord> aggregates(PreviewRecord point, String interval) {
    if (point['active_binding_id'] == null ||
        scenario == PreviewScenario.empty) {
      return [];
    }
    final values = <DateTime, int>{};
    if (interval == 'hour') {
      final today = bin(anchor, 'day');
      // Three accepted intervals total the same 0.750 kWh as today's daily bin.
      final count = myt.hour < 2 ? myt.hour + 1 : 3;
      for (var i = 0; i < count; i++) {
        final at = today.add(Duration(hours: myt.hour - i));
        values[at] = 750 ~/ count;
      }
    } else {
      for (final entry in daily.entries) {
        final key = bin(entry.key, interval);
        values[key] = (values[key] ?? 0) + entry.value;
      }
    }
    return [
      for (final entry in values.entries)
        {
          'id': '${point['id']}_${interval}_${entry.key.toIso8601String()}',
          'monitoring_point_id': point['id'],
          'interval': interval,
          'interval_start': entry.key.toIso8601String(),
          'interval_end': next(entry.key, interval).toIso8601String(),
          'local_label': interval == 'month'
              ? entry.key
                    .add(const Duration(hours: 8))
                    .toIso8601String()
                    .substring(0, 7)
              : entry.key
                    .add(const Duration(hours: 8))
                    .toIso8601String()
                    .substring(0, interval == 'hour' ? 13 : 10)
                    .replaceFirst('T', ' '),
          'observed_kwh': kwh(entry.value),
          'quality': 'PARTIAL',
          'complete': false,
          'has_unallocated': false,
          'has_gaps': false,
          'baseline_count': 1,
          'delta_count': 3,
          'revision': 4,
          'last_checkpoint_id': previewId(500),
          'policy_version': 'observed-v1',
          'updated_at': stamp,
        },
    ];
  }

  String rateId(String key) => previewId(600 + int.parse(key, radix: 16));
  PreviewRecord rate(String key, String period) => {
    'id': rateId(key),
    'monitoring_point_id': key,
    'mode': 'CUSTOM_FIXED_RATE',
    'effective_month': DateTime.utc(
      myt.year,
      myt.month - 1,
    ).toIso8601String().substring(0, 7),
    'rate_rm_per_kwh': '0.50',
    'version': 1,
    'supersedes_id': null,
    'created_at': stamp,
    'created_by': ownerUid,
    'algorithm_version': 'custom-preview-v1',
  };
  PreviewRecord pricing(String key) => {
    'monitoring_point_id': key,
    'version': 1,
    'active': rate(key, month),
    'scheduled': null,
    'history': [rate(key, month)],
    'non_posting': true,
  };
  PreviewRecord cost(PreviewRecord point, String period) {
    final date = DateTime.tryParse('$period-01T00:00:00Z');
    if (date == null) throw const FormatException('Invalid month');
    final start = DateTime.utc(
      date.year,
      date.month,
    ).subtract(const Duration(hours: 8));
    final rows = aggregates(
      point,
      'month',
    ).where((r) => r['interval_start'] == start.toIso8601String());
    final measured = rows.isNotEmpty;
    final milli = daily.entries
        .where((e) => bin(e.key, 'month') == start)
        .fold<int>(0, (sum, e) => sum + e.value);
    return {
      'monitoring_point_id': point['id'], 'period_key': period,
      'interval_start': start.toIso8601String(),
      'interval_end': next(start, 'month').toIso8601String(),
      'calculation_availability': measured ? 'AVAILABLE' : 'NO_MEASURED_DELTA',
      'usage_completeness': measured ? 'PARTIAL' : 'UNKNOWN',
      'observed_kwh': measured ? kwh(milli) : null,
      // RM0.50 per kWh: exact integer arithmetic, not floating-point money.
      'unrounded_cost_rm': measured
          ? '${milli ~/ 2000}.${((milli % 2000) * 5).toString().padLeft(4, '0')}'
          : null,
      'rounded_preview_sen': measured ? (milli + 10) ~/ 20 : null,
      'rate_version_id': rateId(point['id']! as String),
      'aggregate_id': measured ? rows.first['id'] : null,
      'aggregate_revision': measured ? 4 : null,
      'algorithm_version': 'custom-preview-v1',
      'warnings': ['PARTIAL_OBSERVATIONS', 'UNVERIFIED_COVERAGE'],
      'non_posting': true, 'calculated_at': stamp,
    };
  }

  PreviewRecord rules(String key) => {
    'monitoring_point_id': key,
    'version': 1,
    'updated_at': stamp,
    'method': 'DETERMINISTIC_RULES',
    'rules': [
      for (final (kind, threshold) in [
        ('HIGH_POWER', '3000'),
        ('POWER_INCREASE', '1500'),
        ('SUSTAINED_HIGH', '2500'),
        ('STALE_REPORTING', '120'),
      ])
        {
          'kind': kind,
          'threshold': threshold,
          'duration_seconds': 180,
          'cooldown_seconds': 300,
          'enabled': true,
        },
    ],
  };
  List<PreviewRecord> alerts(String key) =>
      scenario == PreviewScenario.empty ||
          get('monitoringPoints', key)?['active_binding_id'] == null
      ? []
      : [
          for (
            var i = 0;
            i < (scenario == PreviewScenario.abnormal ? 3 : 1);
            i++
          )
            {
              'id': previewId(700 + int.parse(key, radix: 16) * 10 + i),
              'monitoring_point_id': key,
              'binding_id':
                  get('monitoringPoints', key)?['active_binding_id'] ??
                  previewId(121),
              'rule': scenario == PreviewScenario.abnormal
                  ? ['HIGH_POWER', 'POWER_INCREASE', 'SUSTAINED_HIGH'][i]
                  : 'STALE_REPORTING',
              'rule_version': 1,
              'duration_seconds': 180,
              'cooldown_seconds': 300,
              'event_at': anchor
                  .subtract(
                    Duration(
                      hours: scenario == PreviewScenario.stale ? 0 : 2,
                      minutes: i + 10,
                    ),
                  )
                  .toIso8601String(),
              'detected_at': stamp,
              'observed_value': scenario == PreviewScenario.abnormal
                  ? (i == 1 ? '2000' : '4800')
                  : '600',
              'threshold': scenario == PreviewScenario.abnormal
                  ? ['3000', '1500', '2500'][i]
                  : '120',
              'unit': scenario == PreviewScenario.abnormal ? 'W' : 'seconds',
              'status': 'DETECTED',
              'category': scenario == PreviewScenario.abnormal
                  ? 'CONSUMPTION'
                  : 'CONNECTIVITY',
              'reading_id': previewId(500),
              'provenance': 'LOCAL_SIMULATOR',
              'quality': scenario == PreviewScenario.abnormal
                  ? 'ACCEPTED'
                  : 'MISSING_OR_STALE',
              'historical_detection_only': true,
            },
        ];
}
