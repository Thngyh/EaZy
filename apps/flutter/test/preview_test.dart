import 'dart:convert';
import 'dart:io';

import 'package:eazy/auth/firebase_bootstrap.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/preview/api.dart';
import 'package:eazy/preview/app.dart';
import 'package:eazy/preview/data.dart';
import 'package:eazy/preview/environment.dart';
import 'package:eazy/preview/identity.dart';
import 'package:eazy/product/capabilities.dart';
import 'package:eazy/product/product_shell.dart';
import 'package:eazy/monitoring/monitoring.dart';
import 'package:eazy/management/management.dart';
import 'package:eazy/design/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'staging_test.dart' show FakeBootstrap;

void main() {
  final contracts = <Map<String, Object?>>[];
  late PreviewIdentityGateway identity;
  late PreviewData data;
  late PreviewApiClient api;
  setUp(() {
    identity = PreviewIdentityGateway()..select(PreviewPersona.owner);
    data = PreviewData(now: DateTime.utc(2026, 11, 28, 4));
    api = PreviewApiClient(identity, data);
  });
  tearDown(() async {
    expect(api.tripwire.attempts, 0);
    api.close();
    await identity.dispose();
  });
  tearDownAll(() {
    final export = Platform.environment['EAZY_PREVIEW_CONTRACT_EXPORT'];
    if (export != null) {
      if (!export.startsWith('/tmp/')) {
        throw StateError('Contract evidence must stay in /tmp');
      }
      File(export).writeAsStringSync(jsonEncode(contracts));
    }
  });
  Future<Map<String, Object?>> record(
    String model,
    String path, {
    String method = 'GET',
    Map<String, Object?>? body,
    Map<String, String>? query,
  }) async {
    final response = await api.request(method, path, body: body, query: query);
    contracts.add({
      'model': model,
      'method': method,
      'path': path,
      'response': response,
    });
    return response;
  }

  test('preview configuration and identity never create credentials or normal fallback', () async {
    final env = PreviewEnvironment();
    expect(env.isPreview, isTrue);
    expect(env.isStaging, isFalse);
    expect(env.projectId, isEmpty);
    expect(env.apiBase.scheme, 'preview');
    expect(env.accountRegistrationEnabled, isFalse);
    expect(await identity.idToken(), isNull);
    await expectLater(
      identity.signIn('ignored', 'ignored'),
      throwsA(isA<ApiFailure>()),
    );
    expect(
      () => AppEnvironment.fromValues({'EAZY_ENV': 'preview'}),
      throwsArgumentError,
    );
    final sdk = FakeBootstrap();
    await expectLater(
      bootstrapFirebase(env, sdk, isWeb: true, isAndroid: false),
      throwsArgumentError,
    );
    expect(sdk.calls, isEmpty);
    final trap = PreviewDenyTransport();
    final accidental = ApiClient(env, identity, client: trap);
    await expectLater(
      accidental.request('GET', 'me'),
      throwsA(isA<ApiFailure>()),
    );
    expect(trap.attempts, 0);
    accidental.close();
  });

  for (final route in [
    'wallets/personal',
    'wallets/transfers',
    'financial/receipts/anything',
    'admin/topup-requests',
    'account',
    'account/profile',
    'account/onboarding',
    'auth/verify',
    'device/telemetry',
    'payments',
    'unknown',
    'https://example.test/api/v1/me',
    '../me',
    'properties?x=1',
  ]) {
    test('forbidden or unknown route $route cannot reach transport', () async {
      for (final method in ['GET', 'POST', 'PATCH', 'DELETE']) {
        await expectLater(
          api.request(
            method,
            route,
            body: {'unsafe': true},
            authenticated: false,
          ),
          throwsA(isA<ApiFailure>()),
        );
      }
    });
  }
  test('known device and rules mutations fail closed too', () async {
    for (final (method, path) in [
      ('POST', 'monitoring-points/${previewId(21)}/device-bindings'),
      ('POST', 'monitoring-points/${previewId(21)}/device-bindings/end'),
      ('PATCH', 'devices/${previewId(221)}'),
      ('PATCH', 'monitoring-points/${previewId(21)}/alert-rules'),
      ('PATCH', 'monitoring-points/${previewId(21)}/pricing'),
    ]) {
      await expectLater(
        api.request(method, path, body: {}),
        throwsA(isA<ApiFailure>()),
      );
    }
  });

  test(
    'all existing required read routes use backend-shaped response contracts',
    () async {
      await record('IdentityResponse', 'me');
      for (final (path, type) in [
        ('properties', 'PropertyView'),
        ('devices', 'DeviceView'),
        ('tenancies', 'TenancyView'),
        ('join-requests', 'JoinView'),
      ]) {
        final page = await record('Page[$type]', path);
        for (final row in page['items']! as List) {
          final id = (row as Map)['id'];
          await record(type, '$path/$id');
        }
      }
      for (final (suffix, type) in [
        ('units', 'UnitView'),
        ('monitoring-points', 'PointView'),
        ('join-requests', 'JoinView'),
        ('join-codes', 'InviteView'),
        ('tenancies', 'TenancyView'),
      ]) {
        await record('Page[$type]', 'properties/${previewId(1)}/$suffix');
      }
      await record('UnitView', 'units/${previewId(11)}');
      await record('Page[TenancyView]', 'units/${previewId(11)}/tenancies');
      for (final scenario in PreviewScenario.values.where(
        (s) => s != PreviewScenario.empty,
      )) {
        data.scenario = scenario;
        await record('LiveView', 'monitoring-points/${previewId(21)}/live');
        await record(
          'PricingView',
          'monitoring-points/${previewId(21)}/pricing',
        );
        await record(
          'PreviewView',
          'monitoring-points/${previewId(21)}/billing/preview',
        );
        await record(
          'RulesView',
          'monitoring-points/${previewId(21)}/alert-rules',
        );
        await record(
          'Page[AlertView]',
          'monitoring-points/${previewId(21)}/alerts',
        );
        await record(
          'EvaluationView',
          'monitoring-points/${previewId(21)}/alerts/evaluate',
          method: 'POST',
          body: {},
        );
        for (final interval in ['hour', 'day', 'month']) {
          await record(
            'UsageView',
            'monitoring-points/${previewId(21)}/usage',
            query: {'interval': interval, 'start': '2026-11-01T00:00:00Z'},
          );
        }
      }
      await record(
        'Page[BindingView]',
        'monitoring-points/${previewId(21)}/device-bindings',
      );
    },
  );

  test('tenant receives only explicit point scopes and read copies cannot mutate store', () async {
    identity.select(PreviewPersona.tenant);
    final props = await api.records('properties');
    expect(props.length, 1);
    final points = await api.records(
      'properties/${previewId(1)}/monitoring-points',
    );
    expect(points.map((p) => p['id']), [previewId(21)]);
    points.single['name'] = 'tampered';
    expect(
      data.get('monitoringPoints', previewId(21))!['name'],
      'Room A demo meter',
    );
    for (final path in [
      'properties/${previewId(2)}',
      'monitoring-points/${previewId(22)}/live',
      'monitoring-points/${previewId(23)}/alerts',
    ]) {
      await expectLater(api.request('GET', path), throwsA(isA<ApiFailure>()));
    }
    await expectLater(
      api.request('POST', 'properties', body: {'name': 'Unauthorized'}),
      throwsA(isA<ApiFailure>()),
    );
  });
  test('ephemeral request approval grants explicit scope and termination removes it', () async {
    identity.select(PreviewPersona.tenant);
    final join = await record(
      'JoinView',
      'join-requests',
      method: 'POST',
      body: {'code': PreviewData.publicJoinCode},
    );
    await expectLater(
      api.request('GET', 'properties/${previewId(2)}'),
      throwsA(isA<ApiFailure>()),
    );
    identity.select(PreviewPersona.owner);
    final lease = await record(
      'TenancyView',
      'join-requests/${join['id']}/approve',
      method: 'POST',
      body: {
        'unit_ids': [previewId(13)],
        'monitoring_point_ids': [previewId(23)],
      },
    );
    identity.select(PreviewPersona.tenant);
    await record('PointView', 'monitoring-points/${previewId(23)}');
    identity.select(PreviewPersona.owner);
    await record(
      'TenancyView',
      'tenancies/${lease['id']}/end',
      method: 'POST',
      body: {'expected_version': 1, 'reason': 'Demo end'},
    );
    identity.select(PreviewPersona.tenant);
    await expectLater(
      api.request('GET', 'monitoring-points/${previewId(23)}/live'),
      throwsA(isA<ApiFailure>()),
    );
  });
  test('property/room creation, edit, unknown reading and invitation conform to schemas', () async {
    final prop = await record(
      'PropertyView',
      'properties',
      method: 'POST',
      body: {'name': 'Synthetic new home'},
    );
    final unit = await record(
      'UnitView',
      'properties/${prop['id']}/units',
      method: 'POST',
      body: {'name': 'Demo room'},
    );
    final point = await record(
      'PointView',
      'properties/${prop['id']}/monitoring-points',
      method: 'POST',
      body: {
        'name': 'Unassigned demo point',
        'unit_id': unit['id'],
        'prepaid_enabled': false,
      },
    );
    await record(
      'PropertyView',
      'properties/${prop['id']}',
      method: 'PATCH',
      body: {
        'name': 'Edited synthetic home',
        'address': 'Invented address',
        'expected_version': 1,
      },
    );
    final live = await record(
      'LiveView',
      'monitoring-points/${point['id']}/live',
    );
    expect(live['latest'], isNull);
    expect(live['freshness'], 'UNKNOWN');
    final cost = await record(
      'PreviewView',
      'monitoring-points/${point['id']}/billing/preview',
    );
    expect(cost['observed_kwh'], isNull);
    expect(cost['rounded_preview_sen'], isNull);
    final code = await record(
      'InviteCreated',
      'properties/${prop['id']}/join-codes',
      method: 'POST',
      body: {},
    );
    await record(
      'InviteView',
      'properties/${prop['id']}/join-codes/${code['id']}/revoke',
      method: 'POST',
      body: {'expected_version': 1},
    );
    await expectLater(
      api.request(
        'PATCH',
        'properties/${prop['id']}',
        body: {'name': 'Stale', 'expected_version': 1},
      ),
      throwsA(isA<ApiFailure>()),
    );
  });
  test('usage is consistent by period, cost uses integer sen, missing months are unknown', () async {
    final point = data.get('monitoringPoints', previewId(21))!;
    final hours = data.aggregates(point, 'hour');
    expect(
      hours.fold<int>(
        0,
        (sum, r) =>
            sum + ((double.parse(r['observed_kwh']! as String) * 1000).round()),
      ),
      750,
    );
    final cost = data.cost(point, '2026-11');
    final sum = data.daily.entries
        .where((e) => e.key.add(const Duration(hours: 8)).month == 11)
        .fold<int>(0, (sum, e) => sum + e.value);
    expect(cost['observed_kwh'], data.kwh(sum));
    expect(cost['rounded_preview_sen'], (sum + 10) ~/ 20);
    final absent = await record(
      'PreviewView',
      'monitoring-points/${previewId(21)}/billing/preview',
      query: {'period': '2020-01'},
    );
    expect(absent['rounded_preview_sen'], isNull);
    expect(data.aggregates(point, 'day').length, 25);
  });
  test(
    'pagination, empty and anonymous selection fail safely without network',
    () async {
      final first = await api.page('properties');
      expect(first.items.length, 2);
      final a = await api.request('GET', 'properties', query: {'limit': '1'});
      final b = await api.request(
        'GET',
        'properties',
        query: {'limit': '1', 'cursor': a['next_cursor']! as String},
      );
      expect(
        (a['items']! as List).single,
        (isNot((b['items']! as List).single)),
      );
      data.scenario = PreviewScenario.empty;
      data.reset();
      expect(await api.records('properties'), isEmpty);
      await identity.signOut();
      await expectLater(api.me(), throwsA(isA<ApiFailure>()));
    },
  );

  test('rejected edits are atomic and time inputs fail closed', () async {
    final original = previewCopy(data.get('properties', previewId(1))!);
    await expectLater(
      api.request(
        'PATCH',
        'properties/${previewId(1)}',
        body: {
          'expected_version': 1,
          'name': 'Do not retain this',
          'address': 5,
        },
      ),
      throwsA(isA<ApiFailure>()),
    );
    expect(data.get('properties', previewId(1)), original);
    for (final query in [
      {'start': 'invalid'},
      {'start': '2026-11-28'},
      {'end': 'invalid'},
      {'cursor': '2026-11-28T00:01:00Z'},
      {'limit': '100'},
    ]) {
      await expectLater(
        api.request(
          'GET',
          'monitoring-points/${previewId(21)}/usage',
          query: query,
        ),
        throwsA(isA<ApiFailure>()),
      );
    }
  });
  test('generated public invitation targets its own property and revoked codes fail', () async {
    final property = await api.request(
      'POST',
      'properties',
      body: {'name': 'Demo invitation home'},
    );
    final invitation = await api.request(
      'POST',
      'properties/${property['id']}/join-codes',
      body: {},
    );
    identity.select(PreviewPersona.tenant);
    final join = await api.request(
      'POST',
      'join-requests',
      body: {'code': invitation['code']},
    );
    expect(join['property_id'], property['id']);
    identity.select(PreviewPersona.owner);
    await api.request(
      'POST',
      'properties/${property['id']}/join-codes/${invitation['id']}/revoke',
      body: {'expected_version': 1},
    );
    identity.select(PreviewPersona.tenant);
    await expectLater(
      api.request('POST', 'join-requests', body: {'code': invitation['code']}),
      throwsA(isA<ApiFailure>()),
    );
  });

  for (final width in [390.0, 1440.0]) {
    testWidgets(
      'production navigation reused for both demo personas at $width',
      (t) async {
        t.view.physicalSize = Size(width, 1100);
        t.view.devicePixelRatio = 1;
        addTearDown(t.view.resetPhysicalSize);
        addTearDown(t.view.resetDevicePixelRatio);
        await t.pumpWidget(const PreviewApp());
        await t.pumpAndSettle();
        expect(find.text('DEMO MODE — SIMULATED DATA'), findsOneWidget);
        for (final role in ['Owner', 'Tenant']) {
          await t.tap(find.text('Demo $role'));
          await t.pumpAndSettle();
          expect(find.byType(ProductSession), findsOneWidget);
          for (final page in ProductPage.values.where(
            (p) => p.allowed(role == 'Owner' ? 'OWNER' : 'TENANT'),
          )) {
            if (width < 720) {
              await t.tap(find.byTooltip('Open navigation'));
              await t.pumpAndSettle();
            }
            final item = find.byKey(ValueKey('nav-${page.name}'));
            if (width < 720) {
              final list = find.descendant(
                of: find.byType(Drawer),
                matching: find.byType(ListView),
              );
              await t.drag(list, const Offset(0, 2000));
              await t.pumpAndSettle();
              await t.scrollUntilVisible(
                item,
                180,
                scrollable: find.descendant(
                  of: list,
                  matching: find.byType(Scrollable),
                ),
              );
            }
            await Scrollable.ensureVisible(t.element(item), alignment: 0.5);
            await t.pumpAndSettle();
            await t.tap(item);
            await t.pumpAndSettle();
            expect(t.takeException(), isNull, reason: page.name);
            expect(find.text('DEMO MODE — SIMULATED DATA'), findsWidgets);
            if (page == ProductPage.finance) {
              expect(find.textContaining('No wallet balance'), findsOneWidget);
              expect(find.byType(TextField), findsNothing);
            }
            if (page == ProductPage.account) {
              expect(find.text('Demo persona information'), findsOneWidget);
            }
          }
        }
        await t.pumpWidget(const SizedBox());
      },
    );
  }
  testWidgets('Preview monitoring and property pages have no polling timers', (
    t,
  ) async {
    Widget host(Widget child) => MaterialApp(theme: eazyTheme(), home: child);
    await t.pumpWidget(host(MonitoringPage(api: api, pointId: previewId(21))));
    await t.pumpAndSettle();
    var before = api.calls.length;
    await t.pump(const Duration(minutes: 2));
    expect(api.calls.length, before);
    await t.pumpWidget(
      host(PropertyWorkspace(api: api, propertyId: previewId(1), owner: true)),
    );
    await t.pumpAndSettle();
    before = api.calls.length;
    await t.pump(const Duration(minutes: 2));
    expect(api.calls.length, before);
    await t.pumpWidget(const SizedBox());
  });
}
