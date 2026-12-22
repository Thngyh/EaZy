import 'dart:async';
import 'dart:convert';

import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/demonstrations/control_demo.dart';
import 'package:eazy/management/management.dart' show Data;
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'foundation_test.dart' show TestIdentity;
import 'management_test.dart' show host, json;
import 'staging_test.dart' show stagingValues;

Data demo({int credit = 10000, bool stopped = false}) => {
  'available': true,
  'synthetic': true,
  'non_posting': true,
  'financial_implementation': 'NOT_STAGE5B',
  'physically_confirmed_supply': 'UNKNOWN',
  'session_id': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
  'scenario': 'POSITIVE_CREDIT',
  'fixture_available_sen': credit,
  'owner_stop': stopped,
  'safety_lock': false,
  'desired': stopped ? 'OFF' : 'ON',
  'simulated_confirmed_supply': 'UNKNOWN',
  'prepaid_enabled': true,
  'online': false,
  'revision': 1,
  'commands': <Data>[],
  'history': <Data>[],
};
Data capability() => {
  'control_demo': true,
  'mode': 'SYNTHETIC_NON_POSTING',
  'physical_control': false,
  'stage5b_posting': false,
};
ApiClient client(
  Future<http.Response> Function(http.Request) handler, {
  AppEnvironment? environment,
}) => ApiClient(
  environment ?? LocalEnvironment(controlDemoEnabled: true),
  TestIdentity(),
  client: MockClient(handler),
);

Future<void> tap(WidgetTester tester, String label) async {
  final finder = find.text(label);
  await tester.ensureVisible(finder);
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

void main() {
  test('demo configuration is opt-in and forbidden in Staging', () {
    expect(AppEnvironment.fromValues({}).controlDemoEnabled, isFalse);
    expect(
      AppEnvironment.fromValues({'EAZY_CONTROL_DEMO_ENABLED': 'true'})
          .controlDemoEnabled,
      isTrue,
    );
    expect(
      () => AppEnvironment.fromValues({'EAZY_CONTROL_DEMO_ENABLED': '1'}),
      throwsArgumentError,
    );
    expect(
      () => AppEnvironment.fromValues({
        ...stagingValues(),
        'EAZY_CONTROL_DEMO_ENABLED': 'true',
      }),
      throwsArgumentError,
    );
    expect(
      AppEnvironment.fromValues(stagingValues()).controlDemoEnabled,
      isFalse,
    );
  });

  for (final width in [390.0, 1440.0]) {
    testWidgets(
      'synthetic labels and unknown physical supply remain visible at $width',
      (tester) async {
        tester.view.physicalSize = Size(width, 1000);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        final api = client(
          (request) async => json(
            request.url.path.endsWith('/capabilities') ? capability() : demo(),
          ),
        );
        await tester.pumpWidget(
          host(ControlDemoPage(api: api, pointId: 'point', owner: false)),
        );
        await tester.pumpAndSettle();
        expect(find.textContaining('DEMO — FICTIONAL CREDIT'), findsOneWidget);
        await tester.ensureVisible(find.text('Physical supply'));
        expect(find.text('Physical supply'), findsOneWidget);
        expect(find.text('RM100.00'), findsOneWidget);
        expect(find.text('Simulate Owner Stop'), findsNothing);
        await tester.ensureVisible(find.text('Fictional activity'));
        expect(
          find.textContaining('DEMO — FICTIONAL CREDIT').hitTestable(),
          findsOneWidget,
        );
        expect(tester.takeException(), isNull);
        await tester.pumpWidget(const SizedBox());
        api.close();
      },
    );
  }

  for (final environment in [
    LocalEnvironment(),
    AppEnvironment.fromValues(stagingValues()),
  ]) {
    testWidgets('${environment.name} without opt-in sends no demo requests', (
      tester,
    ) async {
      var requests = 0;
      final api = client((_) async {
        requests++;
        return json({});
      }, environment: environment);
      await tester.pumpWidget(
        host(ControlDemoPage(api: api, pointId: 'point', owner: true)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Local demo unavailable'), findsOneWidget);
      expect(requests, 0);
      await tester.pumpWidget(const SizedBox());
      api.close();
    });
  }

  testWidgets(
    '503 retry preserves the exact action key and hides uncertain credit',
    (tester) async {
      final requests = <Data>[];
      final api = client((request) async {
        if (request.method == 'POST') {
          requests.add(jsonDecode(request.body) as Data);
          if (requests.length == 1) {
            return json({
              'error': {'code': 'INJECTED_LOSS'},
            }, 503);
          }
          return json({
            ...demo(stopped: true),
            'outcome': 'SIMULATED_STOP_REQUESTED',
          });
        }
        return json(
          request.url.path.endsWith('/capabilities') ? capability() : demo(),
        );
      });
      await tester.pumpWidget(
        host(ControlDemoPage(api: api, pointId: 'point', owner: true)),
      );
      await tester.pumpAndSettle();
      await tap(tester, 'Simulate Owner Stop');
      await tap(tester, 'Confirm simulation');
      expect(find.textContaining('outcome is unconfirmed'), findsOneWidget);
      expect(find.text('RM100.00'), findsNothing);
      await tap(tester, 'Retry');
      expect(requests, hasLength(2));
      expect(requests[0], requests[1]);
      expect(requests[0]['confirmed'], isTrue);
      expect(find.text('RM100.00'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets('actual scope denial clears cached credit and cancels polling', (
    tester,
  ) async {
    var reads = 0;
    final api = client((request) async {
      if (request.url.path.endsWith('/capabilities')) return json(capability());
      reads++;
      return reads == 1
          ? json(demo())
          : json({
              'error': {'code': 'NOT_FOUND'},
            }, 404);
    });
    await tester.pumpWidget(
      host(ControlDemoPage(api: api, pointId: 'point', owner: false)),
    );
    await tester.pumpAndSettle();
    expect(find.text('RM100.00'), findsOneWidget);
    await tester.pump(const Duration(seconds: 11));
    await tester.pumpAndSettle();
    expect(find.text('RM100.00'), findsNothing);
    expect(find.textContaining('Access denied'), findsOneWidget);
    final finalReads = reads;
    await tester.pump(const Duration(seconds: 30));
    expect(reads, finalReads);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });

  testWidgets(
    'a stale poll response cannot overwrite a newer successful top-up',
    (tester) async {
      final old = Completer<http.Response>();
      var reads = 0;
      final api = client((request) async {
        if (request.url.path.endsWith('/capabilities')) {
          return json(capability());
        }
        if (request.method == 'POST') {
          return json({
            ...demo(credit: 11000),
            'outcome': 'SIMULATED_TOP_UP_RECORDED',
          });
        }
        reads++;
        return reads == 1 ? json(demo()) : old.future;
      });
      await tester.pumpWidget(
        host(ControlDemoPage(api: api, pointId: 'point', owner: false)),
      );
      await tester.pumpAndSettle();
      await tester.pump(const Duration(seconds: 11));
      await tester.pump();
      await tap(tester, 'Simulate RM10 top-up');
      await tap(tester, 'Confirm simulation');
      expect(find.text('RM110.00'), findsOneWidget);
      old.complete(json(demo()));
      await tester.pumpAndSettle();
      expect(find.text('RM110.00'), findsOneWidget);
      expect(find.text('RM100.00'), findsNothing);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets(
    'server response cannot label physical confirmation or posting as a demo',
    (tester) async {
      final api = client(
        (request) async => json(
          request.url.path.endsWith('/capabilities')
              ? capability()
              : {
                  ...demo(),
                  'physically_confirmed_supply': 'ON',
                  'non_posting': false,
                },
        ),
      );
      await tester.pumpWidget(
        host(ControlDemoPage(api: api, pointId: 'point', owner: false)),
      );
      await tester.pumpAndSettle();
      expect(find.text('RM100.00'), findsNothing);
      expect(
        find.textContaining('Unexpected demonstration state'),
        findsOneWidget,
      );
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );
}
