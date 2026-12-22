import 'dart:convert';

import 'package:eazy/alerts/alerts.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/reports/reports.dart';
import 'package:eazy/product/feature_pages.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';

import 'management_test.dart' show apiWith, host, json;
import 'staging_test.dart' show stagingValues, FakeIdentity, healthValues;

Map<String, Object?> preview() => {
  'period_key': '2026-11',
  'rounded_preview_sen': 288,
  'observed_kwh': '5.75',
  'calculation_availability': 'AVAILABLE',
  'usage_completeness': 'PARTIAL',
  'rate_version_id': 'reviewed-revision',
  'aggregate_revision': 2,
  'warnings': ['PARTIAL_OBSERVATIONS'],
};
Map<String, Object?> event() => {
  'id': 'event',
  'monitoring_point_id': 'point',
  'rule': 'HIGH_POWER',
  'rule_version': 1,
  'observed_value': '720',
  'threshold': '500',
  'unit': 'W',
  'event_at': '2026-11-25T04:00:00Z',
  'status': 'DETECTED',
  'category': 'CONSUMPTION',
  'provenance': 'LOCAL_SIMULATOR',
};
Map<String, Object?> rules() => {
  'version': 1,
  'rules': [
    {
      'kind': 'HIGH_POWER',
      'threshold': '500',
      'enabled': true,
      'cooldown_seconds': 300,
      'duration_seconds': 60,
    },
  ],
};

void size(WidgetTester t, double width) {
  t.view.physicalSize = Size(width, 1400);
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.resetPhysicalSize);
  addTearDown(t.view.resetDevicePixelRatio);
}

void main() {
  testWidgets(
    'Spark usage retains successful sections when the cost API times out',
    (t) async {
      size(t, 1200);
      final env = StagingEnvironment({
        ...stagingValues(android: true),
        'FIREBASE_PROJECT_ID': 'eazy-staging-4aca4',
        'EAZY_STAGING_PROJECT_ID': 'eazy-staging-4aca4',
        'FIREBASE_AUTH_DOMAIN': 'eazy-staging-4aca4.firebaseapp.com',
        'EAZY_API_BASE_URL': 'https://192.168.0.2:18443/api/v1',
        'EAZY_SPARK_LOCAL': 'true',
        'EAZY_SPARK_CA_CERTIFICATE': 'YQ==',
      });
      var failCost = true;
      final api = ApiClient(
        env,
        FakeIdentity(),
        client: MockClient((request) async {
          final path = request.url.path;
          if (path.endsWith('/health')) {
            return json({...healthValues(), 'project_id': env.projectId});
          }
          if (path.endsWith('/preview')) {
            return failCost
                ? json({
                    'error': {'code': 'DATABASE_UNAVAILABLE'},
                  }, 503)
                : json(preview());
          }
          if (path.endsWith('/live')) {
            return json({
              'freshness': 'FRESH',
              'quality': 'ACCEPTED',
              'latest': {'power_w': '600'},
            });
          }
          return json({'items': <Object?>[], 'next_cursor': null});
        }),
      );
      await t.pumpWidget(
        host(ReportsPage(api: api, pointId: 'point', consumer: true)),
      );
      await t.pumpAndSettle();
      expect(find.text('600 W'), findsOneWidget);
      expect(
        find.text(
          'Cost estimate is temporarily unavailable. Refresh report to retry.',
        ),
        findsOneWidget,
      );
      failCost = false;
      await t.tap(find.byTooltip('Refresh report'));
      await t.pumpAndSettle();
      expect(find.text('600 W'), findsOneWidget);
      expect(
        find.text(
          'Cost estimate is temporarily unavailable. Refresh report to retry.',
        ),
        findsNothing,
      );
      await t.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets(
    'property picker exposes a separate actionable accessible control',
    (t) async {
      final semantics = t.ensureSemantics();
      final api = apiWith(
        (request) async => json({
          'items': [
            {
              'id': 'a' * 32,
              'name': request.url.path.endsWith('/monitoring-points')
                  ? 'Authorized point'
                  : 'Authorized home',
            },
          ],
          'next_cursor': null,
        }),
      );
      await t.pumpWidget(host(PointPickerPage(api: api, owner: true)));
      await t.pumpAndSettle();
      final data = t
          .getSemantics(find.byType(DropdownButtonFormField<String>))
          .getSemanticsData();
      expect(data.flagsCollection.isButton, isTrue);
      expect(data.hasAction(SemanticsAction.tap), isTrue);
      expect(data.label, contains('Select property'));
      await t.tap(find.byType(DropdownButtonFormField<String>));
      await t.pumpAndSettle();
      expect(find.text('Authorized home'), findsOneWidget);
      await t.tap(find.text('Authorized home'));
      await t.pumpAndSettle();
      final point = t
          .getSemantics(find.widgetWithText(ListTile, 'Authorized point'))
          .getSemanticsData();
      expect(point.flagsCollection.isButton, isTrue);
      expect(point.hasAction(SemanticsAction.tap), isTrue);
      expect(point.label, contains('Authorized point'));
      await t.pumpWidget(const SizedBox());
      semantics.dispose();
      api.close();
    },
  );

  testWidgets('a counter baseline is unknown consumption, not zero usage', (
    t,
  ) async {
    size(t, 1280);
    final api = apiWith((request) async {
      if (request.url.path.endsWith('/usage')) {
        return json({
          'items': [
            {
              'local_label': 'Baseline only',
              'observed_kwh': '0',
              'delta_count': 0,
              'revision': 1,
              'has_gaps': false,
              'has_unallocated': false,
            },
          ],
          'next_cursor': null,
        });
      }
      if (request.url.path.endsWith('/preview')) {
        return json({
          ...preview(),
          'rounded_preview_sen': null,
          'observed_kwh': null,
          'calculation_availability': 'NO_MEASURED_DELTA',
        });
      }
      return json({'items': <Object?>[], 'next_cursor': null});
    });
    await t.pumpWidget(host(ReportsPage(api: api, pointId: 'point')));
    await t.pumpAndSettle();
    expect(find.text('Baseline only · Unknown kWh'), findsOneWidget);
    expect(find.text('Baseline only · 0 kWh'), findsNothing);
    expect(find.textContaining('RM2.88'), findsNothing);
    await t.pumpWidget(const SizedBox());
    api.close();
  });

  for (final width in [390.0, 1280.0]) {
    testWidgets(
      'report scoped periods exact amounts quality and no wallet at $width',
      (t) async {
        size(t, width);
        final intervals = <String>[];
        final paths = <String>[];
        final api = apiWith((request) async {
          paths.add(request.url.path);
          if (request.url.path.endsWith('/usage')) {
            intervals.add(request.url.queryParameters['interval']!);
            return json({
              'items': [
                {
                  'local_label': '2026-11-25',
                  'observed_kwh': '5.75',
                  'revision': 2,
                  'has_gaps': true,
                  'has_unallocated': true,
                },
              ],
              'next_cursor': null,
              'has_quarantined_epochs': true,
            });
          }
          if (request.url.path.endsWith('/preview')) return json(preview());
          return json({
            'items': [event()],
            'next_cursor': null,
          });
        });
        await t.pumpWidget(host(ReportsPage(api: api, pointId: 'point')));
        await t.pumpAndSettle();
        expect(find.textContaining('5.75 kWh'), findsWidgets);
        expect(find.textContaining('Unknown'), findsOneWidget);
        expect(find.textContaining('Quarantined'), findsOneWidget);
        await t.tap(find.text('Today'));
        await t.pumpAndSettle();
        await t.tap(find.text('Month'));
        await t.pumpAndSettle();
        expect(intervals, ['day', 'hour', 'day']);
        await t.scrollUntilVisible(
          find.textContaining('RM2.88'),
          250,
          scrollable: find.byType(Scrollable).first,
        );
        expect(find.textContaining('RM2.88'), findsOneWidget);
        expect(find.textContaining('reviewed-revision'), findsOneWidget);
        expect(
          paths.any((p) => p.contains('wallet') || p.contains('financial')),
          false,
        );
        expect(t.takeException(), isNull);
        await t.pumpWidget(const SizedBox());
        api.close();
      },
    );

    testWidgets('owner can configure rules and explicit evaluation at $width', (
      t,
    ) async {
      size(t, width);
      final mutations = <String>[];
      final api = apiWith((request) async {
        if (request.method == 'PATCH') {
          final body = jsonDecode(request.body);
          expect(body['expected_version'], 1);
          expect(body['rules'].single['kind'], 'HIGH_POWER');
          expect(body['rules'].single['threshold'], '500');
          mutations.add('config');
          return json(rules());
        }
        if (request.method == 'POST') {
          expect(request.url.path.endsWith('/alerts/evaluate'), true);
          mutations.add('evaluate');
          return json({
            'evidence_status': 'ACCEPTED_PARTIAL',
            'samples_examined': 2,
            'created': [event()],
          });
        }
        return json(
          request.url.path.endsWith('/alert-rules')
              ? rules()
              : {
                  'items': [event()],
                  'next_cursor': null,
                },
        );
      });
      await t.pumpWidget(
        host(AlertsPage(api: api, pointId: 'point', owner: true)),
      );
      await t.pumpAndSettle();
      await t.scrollUntilVisible(
        find.text('Save point rules'),
        250,
        scrollable: find.byType(Scrollable).first,
      );
      await t.tap(find.text('Save point rules'));
      await t.pumpAndSettle();
      await t.ensureVisible(find.text('Evaluate accepted evidence'));
      await t.tap(find.text('Evaluate accepted evidence'));
      await t.pumpAndSettle();
      expect(mutations, ['config', 'evaluate']);
      expect(find.textContaining('ACCEPTED_PARTIAL'), findsOneWidget);
      expect(t.takeException(), isNull);
      await t.pumpWidget(const SizedBox());
      api.close();
    });
  }

  for (final status in [401, 403, 404, 503]) {
    testWidgets(
      'report denial $status clears all evidence and retries honestly',
      (t) async {
        bool denied = false;
        final api = apiWith((request) async {
          if (denied) {
            return json({
              'error': {'code': 'DENIED'},
            }, status);
          }
          if (request.url.path.endsWith('/preview')) return json(preview());
          return json({'items': <Object?>[], 'next_cursor': null});
        });
        await t.pumpWidget(host(ReportsPage(api: api, pointId: 'point')));
        await t.pumpAndSettle();
        await t.scrollUntilVisible(
          find.textContaining('RM2.88'),
          250,
          scrollable: find.byType(Scrollable).first,
        );
        expect(find.textContaining('RM2.88'), findsOneWidget);
        denied = true;
        await t.tap(find.byTooltip('Refresh report'));
        await t.pumpAndSettle();
        expect(find.textContaining('RM2.88'), findsNothing);
        expect(find.text('Retry'), findsOneWidget);
        await t.pumpWidget(const SizedBox());
        api.close();
      },
    );

    testWidgets('tenant read only and alert denial $status clears history', (
      t,
    ) async {
      bool denied = false;
      final api = apiWith((request) async {
        if (denied) {
          return json({
            'error': {'code': 'DENIED'},
          }, status);
        }
        expect(request.method, 'GET');
        return json(
          request.url.path.endsWith('/alert-rules')
              ? rules()
              : {
                  'items': [event()],
                  'next_cursor': null,
                },
        );
      });
      await t.pumpWidget(
        host(AlertsPage(api: api, pointId: 'point', owner: false)),
      );
      await t.pumpAndSettle();
      expect(find.text('Save point rules'), findsNothing);
      expect(find.textContaining('HIGH_POWER'), findsWidgets);
      denied = true;
      await t.tap(find.byTooltip('Refresh alert history'));
      await t.pumpAndSettle();
      expect(find.textContaining('HIGH_POWER'), findsNothing);
      expect(find.textContaining('720'), findsNothing);
      await t.pumpWidget(const SizedBox());
      api.close();
    });
  }
}
