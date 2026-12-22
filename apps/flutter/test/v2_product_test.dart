import 'dart:async';
import 'dart:convert';

import 'package:eazy/app.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/product/property_pages.dart';
import 'package:eazy/product/support_page.dart';
import 'package:eazy/wallets/wallets.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'foundation_test.dart' show TestIdentity;

class V2Identity extends TestIdentity {
  @override
  Stream<AppIdentity?> get changes =>
      Stream.value(const AppIdentity('test-person'));
}

http.Response reply(Object value, [int code = 200]) => http.Response(
  jsonEncode(value),
  code,
  headers: {'content-type': 'application/json'},
);
Map<String, Object?> page([List<Object?> items = const []]) => {
  'items': items,
  'next_cursor': null,
};
final prop = {
  'id': 'a' * 32,
  'name': 'Synthetic Rental',
  'address': '',
  'version': 1,
  'schema_version': 2,
  'usage': 'RENTAL',
  'billing_mode': 'PREPAID',
  'monitoring_point_id': 'b' * 32,
};

void main() {
  testWidgets(
    'Consumer transaction history shows timestamp, named transfer, signed amount and receipt',
    (tester) async {
      tester.view.physicalSize = const Size(320, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final row = <String, Object?>{
        'id': 'a' * 64,
        'receipt_id': 'r' * 64,
        'transaction_id': 't' * 64,
        'transaction_type': 'transfer',
        'property_name': 'Apple House',
        'source_type': 'personal',
        'destination_type': 'home',
        'posted_at': '2026-12-19T04:57:00Z',
        'delta_sen': -1380,
        'amount_sen': 1380,
        'status': 'posted',
      };
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient(
          (request) async => request.url.path.endsWith('/transactions')
              ? reply(page([row]))
              : reply(row),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: WalletHistoryPage(api: api, walletId: 'w' * 64, consumer: true),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('19 Dec 2026, 12:57'), findsOneWidget);
      expect(find.text('Transfer to Apple House'), findsOneWidget);
      expect(find.text('-RM13.80'), findsOneWidget);
      expect(find.text('Personal Wallet to Home Wallet'), findsOneWidget);
      await tester.tap(find.text('Transfer to Apple House'));
      await tester.pumpAndSettle();
      expect(find.text('Transfer successful'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets(
    'Transfer selects a named Property and directly renders the downloadable receipt',
    (tester) async {
      final posted = <Map<String, dynamic>>[];
      final response = Completer<http.Response>();
      final record = <String, Object?>{
        'transaction_id': 'a' * 64,
        'receipt_id': 'a' * 64,
        'transaction_type': 'transfer',
        'property_name': 'Apple House',
        'source_type': 'personal',
        'destination_type': 'home',
        'amount_sen': 500,
        'posted_at': '2026-12-22T00:00:00Z',
        'status': 'posted',
      };
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient((request) async {
          if (request.method == 'POST') {
            posted.add(jsonDecode(request.body) as Map<String, dynamic>);
            return response.future;
          }
          return reply(record);
        }),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: WalletOperationPage(
            api: api,
            walletId: 'p' * 64,
            kind: 'transfer',
            consumer: true,
            availableSen: 1200,
            homes: [
              {'id': 'a' * 64, 'property_name': 'Property 1'},
              {'id': 'b' * 64, 'property_name': 'Apple House'},
            ],
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.byType(DropdownButtonFormField<String>));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Apple House').last);
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).first, '5');
      await tester.tap(find.text('Confirm simulated operation'));
      await tester.pump();
      expect(find.text('Submitting…'), findsOneWidget);
      expect(find.text('Pending'), findsNothing);
      response.complete(
        reply({'id': 'a' * 64, 'receipt_id': 'a' * 64, 'status': 'posted'}),
      );
      await tester.pumpAndSettle();
      expect(posted.single['destination_wallet_id'], 'b' * 64);
      expect(find.text('Transfer successful'), findsOneWidget);
      expect(find.textContaining('Apple House'), findsWidgets);
      expect(find.text('Download receipt PDF'), findsOneWidget);
      expect(find.text('View receipt'), findsNothing);
      final pdf = await receiptPdf(record);
      expect(String.fromCharCodes(pdf.take(4)), '%PDF');
      const channel = 'dev.flutter.pigeon.file_saver.FileSaverHostApi.saveAs';
      final messenger =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      var pickerCalls = 0;
      messenger.setMockMessageHandler(channel, (message) async {
        pickerCalls++;
        return const StandardMessageCodec().encodeMessage(<Object?>[
          'receipt.pdf',
        ]);
      });
      addTearDown(() => messenger.setMockMessageHandler(channel, null));
      expect(await downloadReceipt(record), isTrue);
      expect(pickerCalls, 1);
      messenger.setMockMessageHandler(
        channel,
        (_) async =>
            const StandardMessageCodec().encodeMessage(<Object?>[null]),
      );
      expect(await downloadReceipt(record), isFalse);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets('tenant management actions are buttons with hover elevation', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final api = ApiClient(
      LocalEnvironment(),
      TestIdentity(),
      client: MockClient((request) async {
        if (request.url.path.endsWith('/join-requests')) {
          return reply(
            page([
              {
                'id': 'request',
                'status': 'PENDING',
                'tenant_uid': 'tenant-123',
              },
            ]),
          );
        }
        return reply(
          page([
            {
              'id': 'tenancy',
              'username': 'Tenant A',
              'tenant_uid': 'tenant-123',
              'status': 'ACTIVE',
              'created_at': '2026-12-22T00:00:00Z',
              'version': 1,
            },
          ]),
        );
      }),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: V2Tenants(api: api, propertyId: 'a' * 32),
      ),
    );
    await tester.pumpAndSettle();
    for (final name in ['Approve', 'Reject', 'Remove']) {
      final button = tester.widget<ElevatedButton>(
        find.widgetWithText(ElevatedButton, name),
      );
      expect(
        button.style!.elevation!.resolve({WidgetState.hovered}),
        greaterThan(button.style!.elevation!.resolve({})!),
      );
    }
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });

  testWidgets(
    'Archived properties expose retained balance and read-only bills',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final paths = <String>[];
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient((request) async {
          paths.add(request.url.path);
          if (request.url.path.endsWith('/properties/archived')) {
            return reply(
              page([
                {
                  ...prop,
                  'lifecycle': 'REMOVED',
                  'removed_at': '2026-12-21T09:00:00Z',
                  'home_wallet_id': 'c' * 32,
                  'retained_balance_sen': 400,
                },
              ]),
            );
          }
          if (request.url.path.endsWith('/bills')) {
            return reply(
              page([
                {
                  'id': 'd' * 32,
                  'period_key': '2026-12',
                  'status': 'CLOSED',
                  'assessed_sen': 100,
                  'collected_sen': 100,
                  'outstanding_sen': 0,
                  'observed_kwh': '2',
                },
              ]),
            );
          }
          return reply({}, 404);
        }),
      );
      await tester.pumpWidget(
        MaterialApp(home: V2ArchivedProperties(api: api)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Synthetic Rental'), findsOneWidget);
      expect(find.text('RM4.00'), findsOneWidget);
      expect(find.text('Transaction history'), findsOneWidget);
      await tester.tap(find.text('Electricity bills'));
      await tester.pumpAndSettle();
      expect(
        find.text('Archived billing history is read-only.'),
        findsOneWidget,
      );
      expect(find.text('Pay outstanding bills'), findsNothing);
      expect(find.textContaining('RM1.00'), findsWidgets);
      expect(paths.last, endsWith('/bills'));
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets('Outstanding bills select and confirm a single total', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final posted = <Map<String, dynamic>>[];
    final bills = [
      {
        'id': 'd' * 32,
        'period_key': '2026-11',
        'status': 'CLOSED',
        'outstanding_sen': 300,
        'due_at': '2026-12-08T00:00:00Z',
      },
      {
        'id': 'e' * 32,
        'period_key': '2026-12',
        'status': 'CLOSED',
        'outstanding_sen': 400,
        'due_at': '2027-01-08T00:00:00Z',
      },
      {
        'id': 'f' * 32,
        'period_key': '2027-01',
        'status': 'OPEN',
        'outstanding_sen': 100,
      },
    ];
    final api = ApiClient(
      LocalEnvironment(),
      TestIdentity(),
      client: MockClient((request) async {
        if (request.url.path.endsWith('/bills/pay')) {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          posted.add(body);
          return reply({
            'status': 'posted',
            'amount_sen': body['expected_total_sen'],
            'bill_ids': body['bill_ids'],
            'receipt_id': 'r' * 32,
          });
        }
        if (request.url.path.endsWith('/bills')) return reply(page(bills));
        return reply({'id': 'p' * 32, 'available_sen': 1000});
      }),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: V2OutstandingPayments(
          api: api,
          propertyId: prop['id'] as String,
          owner: false,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Personal Wallet'), findsOneWidget);
    await tester.ensureVisible(find.text('Select all'));
    await tester.tap(find.text('Select all'));
    await tester.pumpAndSettle();
    expect(find.text('2 selected'), findsOneWidget);
    await tester.tap(find.text('Pay bills'));
    await tester.pumpAndSettle();
    expect(posted, isEmpty);
    await tester.tap(find.text('Confirm payment'));
    await tester.pumpAndSettle();
    expect(posted.single['expected_total_sen'], 700);
    expect(posted.single['bill_ids'], ['d' * 32, 'e' * 32]);
    expect(find.text('Payment successful'), findsOneWidget);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });

  testWidgets(
    'Terms have readable sections and reflect manual outstanding payments',
    (tester) async {
      tester.view.physicalSize = const Size(320, 740);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        const MaterialApp(
          home: SupportPage(topic: SupportTopic.terms, owner: false),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Demo funds'), findsOneWidget);
      await tester.ensureVisible(find.text('Monthly bills'));
      expect(
        find.textContaining('Select and confirm the closed bills'),
        findsOneWidget,
      );
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'legacy Tenant Usage fails closed without selecting an arbitrary point',
    (tester) async {
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient(
          (r) async => reply(
            page(
              r.url.path.endsWith('/properties')
                  ? [
                      {
                        ...prop,
                        'schema_version': 1,
                        'monitoring_point_id': null,
                      },
                    ]
                  : [],
            ),
          ),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(home: TenantProperty(api: api, usage: true)),
      );
      await tester.pumpAndSettle();
      expect(find.textContaining('review required'), findsOneWidget);
      expect(find.text('Open Electricity Usage'), findsNothing);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  testWidgets(
    'Property overview labels unverified pilot evidence without financial acceptance',
    (tester) async {
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient((r) async {
          final path = r.url.path;
          if (path.endsWith('/point')) {
            return reply({'id': 'b' * 32, 'active_binding_id': 'c' * 32});
          }
          if (path.endsWith('/live')) {
            return reply({
              'provenance': 'PZEM_PILOT',
              'data_origin': 'UNVERIFIED_DEVICE',
              'simulation': false,
              'quality': 'UNKNOWN',
              'freshness': 'UNKNOWN',
              'latest': null,
            });
          }
          if (path.endsWith('/billing/preview')) {
            return reply({'observed_kwh': null, 'rounded_preview_sen': null});
          }
          if (path.endsWith('/alerts') || path.endsWith('/home')) {
            return reply(page());
          }
          return reply(prop);
        }),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: V2PropertyDetail(api: api, propertyId: 'a' * 32, owner: true),
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.text(
          'Unverified meter data · not accepted for Demo billing or physical control',
        ),
        findsOneWidget,
      );
      expect(find.text('Unknown'), findsWidgets);
      expect(find.text('0 W'), findsNothing);
      expect(find.text('0 kWh'), findsNothing);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );

  for (final role in ['OWNER', 'TENANT']) {
    for (final width in [320.0, 390.0, 768.0, 1024.0, 1440.0]) {
      testWidgets(
        '$role has the approved primary destinations at $width and no legacy management',
        (tester) async {
          tester.view.physicalSize = Size(width, 1000);
          tester.view.devicePixelRatio = 1;
          addTearDown(tester.view.resetPhysicalSize);
          addTearDown(tester.view.resetDevicePixelRatio);
          final identity = V2Identity();
          final api = ApiClient(
            LocalEnvironment(),
            identity,
            client: MockClient((r) async {
              if (r.url.path.endsWith('/me')) {
                return reply({'uid': 'test-person', 'role': role});
              }
              return reply(page());
            }),
          );
          await tester.pumpWidget(EaZyApp(identity: identity, api: api));
          await tester.pumpAndSettle();
          if (width < 720) {
            final bar = tester.widget<NavigationBar>(
              find.byType(NavigationBar),
            );
            expect(bar.destinations.length, role == 'OWNER' ? 5 : 4);
            expect(
              bar.destinations
                  .cast<NavigationDestination>()
                  .map((d) => d.label)
                  .toList(),
              role == 'OWNER'
                  ? ['Home', 'Properties', 'Wallet', 'Tenants', 'Account']
                  : ['Home', 'Property', 'Wallet', 'Account'],
            );
          } else {
            expect(find.byType(NavigationRail), findsNothing);
            expect(find.byKey(const ValueKey('desktop-menu')), findsOneWidget);
            await tester.tap(find.byKey(const ValueKey('desktop-menu')));
            await tester.pumpAndSettle();
            expect(find.text('Wallet'), findsOneWidget);
            expect(
              find.text('Tenants'),
              role == 'OWNER' ? findsOneWidget : findsNothing,
            );
            await tester.tap(find.byKey(const ValueKey('nav-account')));
            await tester.pumpAndSettle();
          }
          expect(find.text('Rooms'), findsNothing);
          expect(find.text('Monitoring points'), findsNothing);
          expect(find.text('Finance'), findsNothing);
          expect(find.text('Auto Transfer'), findsNothing);
          if (width < 720) {
            await tester.tap(find.byKey(const ValueKey('nav-account')));
            await tester.pumpAndSettle();
          }
          expect(find.text('My Profile'), findsOneWidget);
          expect(find.text('My Wallet'), findsNothing);
          expect(find.text('Preferences'), findsNothing);
          expect(find.text('Log Out'), findsOneWidget);
          await tester.tap(find.widgetWithText(TextButton, 'EaZy'));
          await tester.pumpAndSettle();
          expect(
            find.byType(role == 'OWNER' ? V2Properties : TenantProperty),
            findsOneWidget,
          );
          expect(tester.takeException(), isNull);
          await tester.pumpWidget(const SizedBox());
          api.close();
        },
      );
    }
  }
  testWidgets(
    'Property form retries one stable key, has no Room/Point fields and enforces Self-use',
    (tester) async {
      final posted = <Map<String, dynamic>>[];
      final api = ApiClient(
        LocalEnvironment(),
        V2Identity(),
        client: MockClient((r) async {
          posted.add(jsonDecode(r.body) as Map<String, dynamic>);
          return posted.length == 1
              ? reply({
                  'error': {'code': 'DATABASE_UNAVAILABLE'},
                }, 503)
              : reply({...prop, ...posted.last}, 201);
        }),
      );
      await tester.pumpWidget(MaterialApp(home: PropertyForm(api: api)));
      await tester.enterText(
        find.widgetWithText(TextFormField, 'Property name'),
        'Synthetic Rental',
      );
      await tester.tap(find.text('Save Property'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save Property'));
      await tester.pumpAndSettle();
      expect(posted.length, 2);
      expect(posted[0]['idempotency_key'], posted[1]['idempotency_key']);
      expect(posted[0].containsKey('owner_uid'), isFalse);
      expect(posted[0].containsKey('unit_id'), isFalse);
      expect(posted[0]['usage'], 'RENTAL');
      expect(posted[0]['billing_mode'], 'MONITORING_ONLY');
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );
  testWidgets('Tenant My Wallet loads independently of Property membership', (
    tester,
  ) async {
    final paths = <String>[];
    final api = ApiClient(
      LocalEnvironment(),
      V2Identity(),
      client: MockClient((r) async {
        paths.add(r.url.path);
        return r.url.path.endsWith('/personal')
            ? reply({
                'id': 'c' * 64,
                'available_sen': 500,
                'wallet_type': 'personal',
              })
            : reply(page());
      }),
    );
    await tester.pumpWidget(
      MaterialApp(home: V2Wallet(api: api, owner: false)),
    );
    await tester.pumpAndSettle();
    expect(find.text('RM5.00'), findsOneWidget);
    expect(find.text('Top Up'), findsOneWidget);
    expect(paths.any((p) => p.contains('/properties')), isFalse);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });
}
