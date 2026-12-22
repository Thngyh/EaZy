import 'dart:async';
import 'dart:convert';
import 'dart:ui' show SemanticsAction;

import 'package:eazy/auth/identity_boundary.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/theme.dart';
import 'package:eazy/product/capabilities.dart';
import 'package:eazy/product/feature_pages.dart';
import 'package:eazy/product/product_shell.dart';
import 'package:eazy/product/scope_guard.dart';
import 'package:eazy/product/property_pages.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'foundation_test.dart' show TestIdentity;
import 'staging_test.dart' show stagingValues, healthValues;

const propertyKey = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
const pointKey = 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
const property = <String, Object?>{
  'id': propertyKey,
  'name': 'Scoped test home',
  'address': 'Synthetic test address',
  'description': '',
  'version': 1,
  'schema_version': 2,
  'usage': 'RENTAL',
  'billing_mode': 'MONITORING_ONLY',
  'monitoring_point_id': pointKey,
};
http.Response response(Object data, [int status = 200]) => http.Response(
  jsonEncode(data),
  status,
  headers: {'content-type': 'application/json'},
);
Map<String, Object?> page([List<Object?> rows = const []]) => {
  'items': rows,
  'next_cursor': null,
};

http.Response fixture(http.Request request, String role) {
  final path = request.url.path.replaceFirst('/api/v1/', '');
  if (path == 'health') return response(healthValues());
  if (path == 'me') return response({'uid': 'test-person', 'role': role});
  if (path == 'properties') return response(page([property]));
  if (path == 'properties/$propertyKey') return response(property);
  if (path == 'properties/$propertyKey/point') {
    return response({'id': pointKey, 'active_binding_id': null, 'version': 1});
  }
  if (path.endsWith('/live')) {
    return response({
      'quality': 'UNKNOWN',
      'freshness': 'UNKNOWN',
      'latest': null,
    });
  }
  if (path.endsWith('/billing/preview')) {
    return response({'observed_kwh': null, 'rounded_preview_sen': null});
  }
  if (path.endsWith('/monitoring-points')) {
    return response(
      page([
        {
          'id': pointKey,
          'name': 'Scoped test meter',
          'version': 1,
          'prepaid_enabled': false,
        },
      ]),
    );
  }
  if (path == 'wallets/personal') {
    return response({'id': 'test-wallet', 'available_sen': 0});
  }
  return response(page());
}

void viewport(WidgetTester tester, double width) {
  tester.view.physicalSize = Size(width, 1000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

Widget host(Widget child) => MaterialApp(
  theme: eazyTheme(),
  home: Scaffold(body: child),
);

void main() {
  for (final role in ['OWNER', 'TENANT']) {
    for (final width in [1280.0, 768.0, 390.0, 360.0]) {
      testWidgets(
        '$role every allowed menu opens honestly at $width; Staging sends no finance requests',
        (tester) async {
          viewport(tester, width);
          final requests = <String>[];
          final api = ApiClient(
            StagingEnvironment(stagingValues()),
            TestIdentity(),
            client: MockClient((request) async {
              requests.add(request.url.path);
              return fixture(request, role);
            }),
          );
          await tester.pumpWidget(
            host(
              ProductSession(
                api: api,
                identity: api.identity,
                profile: IdentityProfile('test-person', role),
              ),
            ),
          );
          await tester.pumpAndSettle();
          for (final destination in [
            ProductPage.overview,
            ProductPage.properties,
            ProductPage.finance,
            if (role == 'OWNER') ProductPage.tenants,
            ProductPage.account,
          ]) {
            if (width >= 720) {
              await tester.tap(find.byTooltip('Menu'));
              await tester.pumpAndSettle();
            }
            final target = find.byKey(ValueKey('nav-${destination.name}'));
            await tester.tap(target);
            await tester.pumpAndSettle();
            expect(
              tester.takeException(),
              isNull,
              reason: '${destination.name} width $width',
            );
          }
          expect(
            requests.where(
              (path) =>
                  RegExp(r'/(wallets|financial|admin)(/|$)').hasMatch(path),
            ),
            isEmpty,
          );
          expect(
            find.byKey(ValueKey(role == 'OWNER' ? 'nav-join' : 'nav-devices')),
            findsNothing,
          );
          await tester.pumpWidget(const SizedBox());
          api.close();
        },
      );
    }
  }

  testWidgets('Local finance uses only existing wallet routes', (tester) async {
    viewport(tester, 1280);
    final calls = <String>[];
    final api = ApiClient(
      LocalEnvironment(),
      TestIdentity(),
      client: MockClient((request) async {
        calls.add(request.url.path);
        return fixture(request, 'TENANT');
      }),
    );
    await tester.pumpWidget(
      host(
        ProductSession(
          api: api,
          identity: api.identity,
          profile: const IdentityProfile('test-person', 'TENANT'),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Menu'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('nav-finance')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Personal Wallet'));
    await tester.pumpAndSettle();
    expect(find.text('Demo Balance'), findsOneWidget);
    expect(calls.where((path) => path.contains('/wallets/')), [
      '/api/v1/wallets/personal',
      '/api/v1/wallets/home',
    ]);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });

  testWidgets(
    'scope denial dismisses nested dialog and clears all prior pages before reauthorization',
    (tester) async {
      viewport(tester, 1280);
      bool revoked = false;
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient(
          (request) async => revoked
              ? response({
                  'error': {'code': 'NOT_FOUND'},
                }, 404)
              : fixture(request, 'OWNER'),
        ),
      );
      await tester.pumpWidget(
        host(
          ProductSession(
            api: api,
            identity: api.identity,
            profile: const IdentityProfile('test-person', 'OWNER'),
          ),
        ),
      );
      await tester.pumpAndSettle();
      final semantics = tester.ensureSemantics();
      expect(
        tester
            .getSemantics(find.bySemanticsLabel('Open Scoped test home'))
            .getSemanticsData()
            .hasAction(SemanticsAction.tap),
        isTrue,
      );
      semantics.dispose();
      await tester.tap(find.text('Scoped test home'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Property Settings'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Meter Connection'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Connect Meter'));
      await tester.pumpAndSettle();
      expect(find.byType(AlertDialog), findsOneWidget);
      revoked = true;
      await tester.pump(const Duration(seconds: 31));
      await tester.pumpAndSettle();
      expect(find.text('Access changed'), findsOneWidget);
      expect(find.byType(AlertDialog), findsNothing);
      expect(find.text('Scoped test home'), findsNothing);
      expect(find.text('Connect Meter'), findsNothing);
      await tester.binding.handlePopRoute();
      await tester.pumpAndSettle();
      expect(find.text('Scoped test home'), findsNothing);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  test(
    'a late successful response cannot resurrect data after concurrent denial',
    () async {
      final delayed = Completer<http.Response>();
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient(
          (request) async => request.url.path.endsWith('/late')
              ? delayed.future
              : response({
                  'error': {'code': 'NOT_FOUND'},
                }, 404),
        ),
      );
      int denials = 0;
      final guard = ScopeGuardApi(api, (_) => denials++);
      final late = guard.request('GET', 'late');
      final expectation = expectLater(
        late,
        throwsA(isA<ApiFailure>().having((e) => e.status, 'status', 403)),
      );
      await expectLater(
        guard.request('GET', 'denied'),
        throwsA(isA<ApiFailure>()),
      );
      delayed.complete(response({'private': 'must-not-be-shown'}));
      await expectation;
      expect(denials, 1);
      guard.close();
      api.close();
    },
  );

  testWidgets('point picker uses scoped properties and actual point list', (
    tester,
  ) async {
    final calls = <String>[];
    final api = ApiClient(
      LocalEnvironment(),
      TestIdentity(),
      client: MockClient((request) async {
        calls.add(request.url.path);
        return fixture(request, 'TENANT');
      }),
    );
    await tester.pumpWidget(host(PointPickerPage(api: api, owner: false)));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(DropdownButtonFormField<String>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Scoped test home').last);
    await tester.pumpAndSettle();
    expect(find.text('Scoped test meter'), findsOneWidget);
    expect(calls, [
      '/api/v1/properties',
      '/api/v1/properties/$propertyKey/monitoring-points',
    ]);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });

  testWidgets(
    'sign-in validates locally, toggles password, explains operator access',
    (tester) async {
      viewport(tester, 390);
      final api = ApiClient(LocalEnvironment(), TestIdentity());
      await tester.pumpWidget(
        host(IdentityBoundary(identity: api.identity, api: api)),
      );
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Sign in to emulator'));
      await tester.tap(find.text('Sign in to emulator'));
      await tester.pumpAndSettle();
      expect(find.text('Enter a valid email address.'), findsOneWidget);
      expect(find.text('Enter your password.'), findsOneWidget);
      await tester.ensureVisible(find.byTooltip('Show password'));
      await tester.tap(find.byTooltip('Show password'));
      await tester.pumpAndSettle();
      expect(find.byTooltip('Hide password'), findsOneWidget);
      await tester.ensureVisible(find.text('Get account access'));
      await tester.tap(find.text('Get account access'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Accounts and recovery are managed'),
        findsOneWidget,
      );
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );
  testWidgets('Tenant deep link cannot select Owner device area', (
    tester,
  ) async {
    viewport(tester, 1280);
    final calls = <String>[];
    final api = ApiClient(
      LocalEnvironment(),
      TestIdentity(),
      client: MockClient((request) async {
        calls.add(request.url.path);
        return fixture(request, 'TENANT');
      }),
    );
    await tester.pumpWidget(
      host(
        ProductSession(
          api: api,
          identity: api.identity,
          profile: const IdentityProfile('test-person', 'TENANT'),
          initialPage: ProductPage.devices,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Scoped test home'), findsOneWidget);
    expect(calls.any((path) => path.endsWith('/devices')), isFalse);
    expect(find.text('Logical devices'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });

  testWidgets(
    'system Back returns from property detail through the nested Navigator',
    (tester) async {
      viewport(tester, 1280);
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient((request) async => fixture(request, 'OWNER')),
      );
      await tester.pumpWidget(
        host(
          ProductSession(
            api: api,
            identity: api.identity,
            profile: const IdentityProfile('test-person', 'OWNER'),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Scoped test home'));
      await tester.pumpAndSettle();
      expect(find.byType(V2PropertyDetail), findsOneWidget);
      await tester.binding.handlePopRoute();
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));
      await tester.pumpAndSettle();
      expect(find.text('Add Property'), findsOneWidget);
      expect(find.byType(V2PropertyDetail), findsNothing);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets(
    'sign-out removes protected nested routes and their open dialogs',
    (tester) async {
      viewport(tester, 1280);
      final identity = LiveIdentity();
      final api = ApiClient(
        LocalEnvironment(),
        identity,
        client: MockClient((request) async => fixture(request, 'OWNER')),
      );
      await tester.pumpWidget(
        host(IdentityBoundary(api: api, identity: identity)),
      );
      identity.controller.add(const AppIdentity('test-person'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Scoped test home'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Property Settings'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Meter Connection'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Connect Meter'));
      await tester.pumpAndSettle();
      expect(find.byType(AlertDialog), findsOneWidget);
      await identity.signOut();
      await tester.pumpAndSettle();
      expect(find.text('Emulator sign-in'), findsOneWidget);
      expect(find.byType(AlertDialog), findsNothing);
      expect(find.text('Scoped test home'), findsNothing);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      await tester.runAsync(() => identity.controller.close());
      api.close();
    },
  );
}

class LiveIdentity extends TestIdentity {
  final controller = StreamController<AppIdentity?>();
  @override
  Stream<AppIdentity?> get changes => controller.stream;
  @override
  Future<void> signOut() async => controller.add(null);
}
