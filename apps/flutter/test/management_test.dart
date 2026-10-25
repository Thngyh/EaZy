import 'dart:convert';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/theme.dart';
import 'package:eazy/management/management.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'foundation_test.dart' show TestIdentity;

http.Response json(Object data, [int status = 200]) =>
    http.Response(jsonEncode(data), status);
const propertyId = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
const unitId = 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
const pointId = 'cccccccccccccccccccccccccccccccc';
Data property = {
  'id': propertyId,
  'name': 'Test property',
  'address': 'Local only',
  'version': 1,
};
Data unit = {
  'id': unitId,
  'name': 'Unit one',
  'description': 'Shared unit',
  'version': 1,
};
Data point = {
  'id': pointId,
  'name': 'Any custom name',
  'description': '',
  'prepaid_enabled': false,
  'active_binding_id': null,
  'unit_id': null,
  'version': 1,
};
ApiClient apiWith(Future<http.Response> Function(http.Request) handler) =>
    ApiClient(LocalEnvironment(), TestIdentity(), client: MockClient(handler));
Widget host(Widget child) => MaterialApp(
  theme: eazyTheme(),
  home: Scaffold(body: child),
);

void main() {
  test(
    'mutation sends Firebase token, version and no client ownership; conflict remains an error',
    () async {
      final api = apiWith((request) async {
        expect(request.url.path, '/api/v1/properties/$propertyId');
        expect(request.method, 'PATCH');
        expect(request.headers['Authorization'], 'Bearer fixture-only-token');
        expect(jsonDecode(request.body), {
          'name': 'Updated',
          'expected_version': 1,
        });
        return json({
          'error': {'code': 'STALE_VERSION'},
        }, 409);
      });
      await expectLater(
        api.request(
          'PATCH',
          'properties/$propertyId',
          body: {'name': 'Updated', 'expected_version': 1},
        ),
        throwsA(isA<ApiFailure>().having((e) => e.status, 'status', 409)),
      );
      api.close();
    },
  );
  test(
    'pagination follows server cursor and rejects a repeating cursor',
    () async {
      int calls = 0;
      final api = apiWith((request) async {
        calls++;
        return json({
          'items': [property],
          'next_cursor': propertyId,
        });
      });
      await expectLater(api.records('properties'), throwsA(isA<ApiFailure>()));
      expect(calls, 2);
      api.close();
    },
  );
  for (final width in [390.0, 1100.0]) {
    testWidgets('Owner creates real API property at width $width', (
      tester,
    ) async {
      tester.view.physicalSize = Size(width, 850);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final created = <Data>[];
      final api = apiWith((request) async {
        if (request.method == 'POST') {
          created.add(
            Map<String, Object?>.from(jsonDecode(request.body) as Map),
          );
          return json(property, 201);
        }
        return json({
          'items': created.isEmpty ? <Data>[] : [property],
          'next_cursor': null,
        });
      });
      await tester.pumpWidget(
        host(
          ManagementHome(
            api: api,
            profile: const IdentityProfile('owner', 'OWNER'),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(FilledButton, 'Create property'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextFormField).first, 'Test property');
      await tester.tap(find.widgetWithText(FilledButton, 'Save'));
      await tester.pumpAndSettle();
      expect(created.single['name'], 'Test property');
      expect(created.single.containsKey('owner_uid'), isFalse);
      expect(find.text('Test property'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    });
    testWidgets('Tenant workspace scopes and denied refresh at width $width', (
      tester,
    ) async {
      tester.view.physicalSize = Size(width, 850);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      bool ended = false;
      final api = apiWith((request) async {
        if (ended) {
          return json({
            'error': {'code': 'NOT_FOUND'},
          }, 404);
        }
        if (request.url.path.endsWith('/units')) {
          return json({
            'items': [unit],
            'next_cursor': null,
          });
        }
        if (request.url.path.endsWith('/monitoring-points')) {
          return json({
            'items': [point],
            'next_cursor': null,
          });
        }
        return json(property);
      });
      await tester.pumpWidget(
        host(PropertyWorkspace(api: api, propertyId: propertyId, owner: false)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Unit one'), findsOneWidget);
      expect(find.text('Edit property'), findsNothing);
      expect(find.text('Create unit'), findsNothing);
      await tester.tap(find.text('Monitoring points'));
      await tester.pumpAndSettle();
      expect(find.text('Any custom name'), findsOneWidget);
      expect(find.text('Assign / replace device'), findsNothing);
      ended = true;
      await tester.tap(find.byTooltip('Refresh workspace'));
      await tester.pumpAndSettle();
      expect(
        find.text('Access denied or resource no longer available.'),
        findsOneWidget,
      );
      expect(find.text('Any custom name'), findsNothing);
      expect(find.text('Test property'), findsNothing);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    });
  }
  testWidgets('approval requires explicit independent scopes', (tester) async {
    Data? selected;
    await tester.pumpWidget(
      host(
        Builder(
          builder: (context) => TextButton(
            onPressed: () async {
              selected = await showDialog<Data>(
                context: context,
                builder: (_) => ScopeDialog(units: [unit], points: [point]),
              );
            },
            child: const Text('Open approval'),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Open approval'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Unit one'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Approve'));
    await tester.pumpAndSettle();
    expect(selected?['unit_ids'], [unitId]);
    expect(selected?['monitoring_point_ids'], isEmpty);
  });
  testWidgets(
    'Tenant join submits code without pretending membership is active',
    (tester) async {
      Data? submitted;
      final api = apiWith((request) async {
        if (request.method == 'POST') {
          submitted = Map<String, Object?>.from(
            jsonDecode(request.body) as Map,
          );
          return json({'id': propertyId, 'status': 'PENDING'});
        }
        return json({
          'items': submitted == null
              ? <Data>[]
              : [
                  {
                    'id': propertyId,
                    'status': 'PENDING',
                    'property_id': unitId,
                  },
                ],
          'next_cursor': null,
        });
      });
      await tester.pumpWidget(host(JoinPage(api: api)));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byType(TextField),
        'private-invitation-for-widget-test-only',
      );
      await tester.tap(
        find.widgetWithText(FilledButton, 'Submit join request'),
      );
      await tester.pumpAndSettle();
      expect(submitted?['code'], 'private-invitation-for-widget-test-only');
      expect(find.textContaining('PENDING'), findsOneWidget);
      expect(find.text('End tenancy'), findsNothing);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );
}
