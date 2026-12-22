import 'dart:convert';

import 'package:eazy/analysis/analysis.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/management/management.dart' show Data;
import 'package:eazy/notifications/notifications.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'foundation_test.dart' show TestIdentity;
import 'management_test.dart' show host, json;
import 'staging_test.dart' show stagingValues;

Data capability = {
  'enabled': true,
  'advisory_only': true,
  'financial_authority': false,
  'physical_control': false,
  'external_delivery': false,
};
Data evidence({bool enough = true}) => {
  'advisory_only': true,
  'non_posting': true,
  'target': 'OBSERVED_ALLOCATED_DAILY_KWH_NOT_TOTAL_CONSUMPTION',
  'status': enough ? 'AVAILABLE_EXPERIMENTAL' : 'INSUFFICIENT_HISTORY',
  'forecast_date': '2026-12-01',
  'data_origin': 'SIMULATED',
  'provenance': 'LOCAL_SIMULATOR',
  'dataset': {
    'coverage': 'PARTIAL_UNVERIFIED_NOT_TOTAL_USAGE',
    'imputation': 'NONE',
    'consecutive_days_through_yesterday': enough ? 70 : 0,
    'minimum_training_days': 42,
    'series': [
      {'date': '2026-11-29', 'observed_kwh': '0.000000'},
      {'date': '2026-11-30', 'observed_kwh': null},
    ],
  },
  'prediction': enough
      ? {
          'selected_method': 'RIDGE_REGRESSION',
          'next_day_observed_kwh': '4.500000',
          'held_out_test': {
            'RIDGE_REGRESSION': {
              'mae_kwh': '0.1',
              'rmse_kwh': '0.2',
              'count': 7,
            },
            'LAST_VALUE': {'mae_kwh': '0.3', 'rmse_kwh': '0.4', 'count': 7},
          },
        }
      : null,
  'estimated_cost': null,
  'anomalies': <Data>[],
  'insights': ['Review unnecessary consumption where safe.'],
};
Data notice({String? read, String delivery = 'READY'}) => {
  'id': 'a' * 64,
  'title': 'Fictional top-up recorded',
  'message': 'No wallet posting or physical command occurred.',
  'category': 'SYNTHETIC_DEMONSTRATION',
  'channel': 'MOCK_ONLY',
  'created_at': '2026-12-01T04:00:00+00:00',
  'read_at': read,
  'delivery_status': delivery,
  'attempts': delivery == 'READY' ? 0 : 1,
};
ApiClient client(
  Future<http.Response> Function(http.Request) handler, {
  AppEnvironment? env,
}) => ApiClient(
  env ?? LocalEnvironment(analysisEnabled: true),
  TestIdentity(),
  client: MockClient(handler),
);
Future<void> tap(WidgetTester tester, String label) async {
  final target = find.text(label);
  await tester.ensureVisible(target);
  await tester.tap(target);
  await tester.pumpAndSettle();
}

void main() {
  test('analysis is explicitly opt-in and Staging rejects enablement', () {
    expect(AppEnvironment.fromValues({}).analysisEnabled, isFalse);
    expect(
      AppEnvironment.fromValues({'EAZY_ANALYSIS_ENABLED': 'true'})
          .analysisEnabled,
      isTrue,
    );
    expect(
      () => AppEnvironment.fromValues({'EAZY_ANALYSIS_ENABLED': 'yes'}),
      throwsArgumentError,
    );
    expect(
      () => AppEnvironment.fromValues({
        ...stagingValues(),
        'EAZY_ANALYSIS_ENABLED': 'true',
      }),
      throwsArgumentError,
    );
    expect(AppEnvironment.fromValues(stagingValues()).analysisEnabled, isFalse);
  });

  for (final change in [
    {'advisory_only': false},
    {'non_posting': false},
    {'target': 'TOTAL_HOUSEHOLD_USAGE'},
  ]) {
    test(
      'analysis refuses a substituted authority/coverage contract $change',
      () {
        expect(
          () => checkedAnalysis({...evidence(), ...change}),
          throwsA(isA<ApiFailure>()),
        );
      },
    );
  }

  for (final width in [390.0, 1440.0]) {
    testWidgets(
      'partial observed forecast and unknown/zero labels stay accurate at $width',
      (tester) async {
        tester.view.physicalSize = Size(width, 1000);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        final api = client(
          (request) async => json(
            request.url.path.endsWith('/capabilities')
                ? capability
                : request.url.path.endsWith('/history')
                ? {'items': <Data>[]}
                : evidence(),
          ),
        );
        await tester.pumpWidget(host(AnalysisPage(api: api, pointId: 'point')));
        await tester.pumpAndSettle();
        expect(find.text('4.500000 kWh'), findsOneWidget);
        expect(find.textContaining('SIMULATION · Test data'), findsOneWidget);
        await tester.ensureVisible(find.text('Recent observations'));
        expect(find.text('30/11/2026: Unknown'), findsOneWidget);
        expect(find.text('29/11/2026: 0.000000 observed kWh'), findsOneWidget);
        expect(
          find.textContaining('ADVISORY ONLY').hitTestable(),
          findsOneWidget,
        );
        expect(tester.takeException(), isNull);
        await tester.pumpWidget(const SizedBox());
        api.close();
      },
    );
  }

  testWidgets('insufficient history has no invented zero forecast', (
    tester,
  ) async {
    final api = client(
      (r) async => json(
        r.url.path.endsWith('/capabilities')
            ? capability
            : r.url.path.endsWith('/history')
            ? {'items': <Data>[]}
            : evidence(enough: false),
      ),
    );
    await tester.pumpWidget(host(AnalysisPage(api: api, pointId: 'point')));
    await tester.pumpAndSettle();
    expect(find.text('Not enough comparable history'), findsOneWidget);
    expect(find.text('4.500000 kWh'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });

  for (final env in [
    LocalEnvironment(),
    AppEnvironment.fromValues(stagingValues()),
  ]) {
    testWidgets('${env.name} default analysis and inbox send zero requests', (
      tester,
    ) async {
      var calls = 0;
      final api = client((_) async {
        calls++;
        return json({});
      }, env: env);
      await tester.pumpWidget(host(AnalysisPage(api: api, pointId: 'point')));
      await tester.pumpAndSettle();
      await tester.pumpWidget(
        host(NotificationsPage(api: api, pointId: 'point')),
      );
      await tester.pumpAndSettle();
      expect(calls, 0);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    });
  }

  testWidgets(
    'actual scope404 clears forecasts and saved history and stops polling',
    (tester) async {
      var probes = 0;
      final api = client((r) async {
        if (r.url.path.endsWith('/access')) {
          probes++;
          return json({
            'error': {'message': 'Scope revoked'},
          }, 404);
        }
        return json(
          r.url.path.endsWith('/capabilities')
              ? capability
              : r.url.path.endsWith('/history')
              ? {'items': <Data>[]}
              : evidence(),
        );
      });
      await tester.pumpWidget(host(AnalysisPage(api: api, pointId: 'point')));
      await tester.pumpAndSettle();
      expect(find.text('4.500000 kWh'), findsOneWidget);
      await tester.pump(const Duration(seconds: 16));
      await tester.pumpAndSettle();
      expect(find.text('4.500000 kWh'), findsNothing);
      await tester.pump(const Duration(seconds: 31));
      expect(probes, 1);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets(
    'notification read and delivery use mock-only empty-body endpoints',
    (tester) async {
      String? read;
      var delivered = false;
      final posts = <String>[];
      final api = client((r) async {
        if (r.method == 'POST') {
          posts.add(r.url.path);
          expect(jsonDecode(r.body), isEmpty);
          if (r.url.path.endsWith('/read')) read = '2026-12-01T04:00:00Z';
          if (r.url.path.endsWith('/deliver-mock')) delivered = true;
          return json(
            notice(
              read: read,
              delivery: delivered ? 'SIMULATED_DELIVERED' : 'READY',
            ),
          );
        }
        return json(
          r.url.path.endsWith('/capabilities')
              ? capability
              : {
                  'external_delivery': false,
                  'items': [
                    notice(
                      read: read,
                      delivery: delivered ? 'SIMULATED_DELIVERED' : 'READY',
                    ),
                  ],
                },
        );
      });
      await tester.pumpWidget(
        host(NotificationsPage(api: api, pointId: 'point')),
      );
      await tester.pumpAndSettle();
      await tap(tester, 'Mark read');
      expect(find.text('Mark read'), findsNothing);
      await tap(tester, 'Simulate delivery');
      expect(
        find.text('Mock receipt recorded · no external delivery'),
        findsOneWidget,
      );
      expect(find.text('Simulate delivery'), findsNothing);
      expect(posts.length, 2);
      expect(posts.every((p) => p.contains('/notifications/')), isTrue);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets(
    'inbox rejects real delivery transport and clears private messages on scope loss',
    (tester) async {
      var revoked = false;
      final api = client((r) async {
        if (r.url.path.endsWith('/access')) {
          revoked = true;
          return json({
            'error': {'message': 'Scope revoked'},
          }, 404);
        }
        return json(
          r.url.path.endsWith('/capabilities')
              ? capability
              : {
                  'external_delivery': false,
                  'items': [notice()],
                },
        );
      });
      await tester.pumpWidget(
        host(NotificationsPage(api: api, pointId: 'point')),
      );
      await tester.pumpAndSettle();
      expect(find.text('Fictional top-up recorded'), findsOneWidget);
      await tester.pump(const Duration(seconds: 16));
      await tester.pumpAndSettle();
      expect(revoked, isTrue);
      expect(find.text('Fictional top-up recorded'), findsNothing);
      expect(find.text('Simulate delivery'), findsNothing);
      await tester.pumpWidget(const SizedBox());
      api.close();
      final unsafe = client(
        (r) async => json(
          r.url.path.endsWith('/capabilities')
              ? capability
              : {
                  'external_delivery': true,
                  'items': [
                    {...notice(), 'channel': 'FCM'},
                  ],
                },
        ),
      );
      await tester.pumpWidget(
        host(NotificationsPage(api: unsafe, pointId: 'point')),
      );
      await tester.pumpAndSettle();
      expect(find.text('Fictional top-up recorded'), findsNothing);
      expect(find.text('Simulate delivery'), findsNothing);
      await tester.pumpWidget(const SizedBox());
      unsafe.close();
    },
  );
}
