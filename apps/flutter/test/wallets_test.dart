import 'dart:async';
import 'dart:convert';

import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/theme.dart';
import 'package:eazy/wallets/wallets.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'foundation_test.dart' show TestIdentity;

http.Response response(Object data, [int status = 200]) =>
    http.Response(jsonEncode(data), status);
ApiClient api(
  Future<http.Response> Function(http.Request) handler, {
  IdentityGateway? identity,
}) => ApiClient(
  LocalEnvironment(),
  identity ?? TestIdentity(),
  client: MockClient(handler),
);
Widget host(Widget child) => MaterialApp(theme: eazyTheme(), home: child);
const personalId =
    'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
const homeId =
    'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
const pointId = 'cccccccccccccccccccccccccccccccc';
const personal = <String, Object?>{
  'id': personalId,
  'wallet_type': 'personal',
  'available_sen': 0,
  'status': 'active',
};
const home = <String, Object?>{
  'id': homeId,
  'wallet_type': 'home',
  'monitoring_point_id': pointId,
  'available_sen': 2500,
  'status': 'active',
};

class RecentIdentity extends TestIdentity implements RecentIdentityGateway {
  int reauthentications = 0;
  @override
  bool get requiresPassword => true;
  @override
  Future<void> reauthenticate({String? password}) async {
    expect(password, 'fixture-password');
    reauthentications++;
  }
}

void main() {
  test('money uses exact integer sen', () {
    expect(money(1), 'RM0.01');
    expect(money(10001), 'RM100.01');
    expect(money(-120), 'RM-1.20');
  });
  for (final width in [390.0, 1100.0]) {
    testWidgets('wallet overview and pending state at $width', (tester) async {
      tester.view.physicalSize = Size(width, 900);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final client = api((request) async {
        if (request.url.path.endsWith('/personal')) {
          return response(personal);
        }
        if (request.url.path.endsWith('/home')) {
          return response({
            'items': [home],
            'next_cursor': null,
          });
        }
        return response({
          'items': [
            {
              'amount_sen': 500,
              'status': 'pending',
              'created_at': '2026-10-27T00:00:00Z',
            },
          ],
          'next_cursor': null,
        });
      });
      await tester.pumpWidget(
        host(
          WalletHome(
            api: client,
            profile: const IdentityProfile('tenant', 'TENANT'),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Personal Wallet'), findsOneWidget);
      expect(find.textContaining('Empty wallet'), findsOneWidget);
      expect(find.textContaining('Pending verification'), findsOneWidget);
      expect(find.text('Authorized Home Wallets'), findsOneWidget);
      expect(find.textContaining('Test administrator'), findsNothing);
      expect(tester.takeException(), isNull);
      client.close();
    });
  }
  testWidgets('loading, access revoked and retry', (tester) async {
    final pending = Completer<http.Response>();
    final client = api((_) => pending.future);
    await tester.pumpWidget(
      host(
        WalletDetail(
          api: client,
          profile: const IdentityProfile('tenant', 'TENANT'),
          walletId: homeId,
          homes: const [home],
        ),
      ),
    );
    await tester.pump();
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    pending.complete(
      response({
        'error': {'code': 'NOT_FOUND'},
      }, 404),
    );
    await tester.pumpAndSettle();
    expect(find.textContaining('Access revoked'), findsOneWidget);
    client.close();
  });
  testWidgets('network retry preserves exact operation payload and key', (
    tester,
  ) async {
    final bodies = <String>[];
    final client = api((request) async {
      bodies.add(request.body);
      expect(request.headers['Authorization'], 'Bearer fixture-only-token');
      if (bodies.length == 1) {
        throw http.ClientException('Test transport interruption');
      }
      return response({'id': 'operation', 'status': 'pending'});
    });
    await tester.pumpWidget(
      host(
        WalletOperationPage(api: client, walletId: personalId, kind: 'topup'),
      ),
    );
    await tester.enterText(find.byType(TextField).first, '10.25');
    await tester.tap(find.text('Confirm simulated operation'));
    await tester.pumpAndSettle();
    expect(find.text('Retry same request'), findsOneWidget);
    expect(find.text('Start New Transaction'), findsNothing);
    await tester.tap(find.text('Retry same request'));
    await tester.pumpAndSettle();
    expect(bodies[0], bodies[1]);
    final payload = jsonDecode(bodies[0]) as Map;
    expect(payload['amount'], '10.25');
    expect(payload['destination_wallet_id'], personalId);
    expect(payload.containsKey('available_sen'), isFalse);
    expect(find.text('Pending verification'), findsOneWidget);
    client.close();
  });
  for (final decline in [
    'INSUFFICIENT_FUNDS',
    'BALANCE_LIMIT',
    'INVALID_AMOUNT',
  ]) {
    testWidgets('confirmed $decline permits new amount and destination', (
      tester,
    ) async {
      final bodies = <Map<String, Object?>>[];
      final otherHome = <String, Object?>{
        ...home,
        'id': 'd'.padLeft(64, 'd'),
        'monitoring_point_id': 'e'.padLeft(32, 'e'),
      };
      final client = api((request) async {
        bodies.add(Map<String, Object?>.from(jsonDecode(request.body) as Map));
        if (bodies.length == 1) {
          return response({
            'error': {'code': decline},
          }, decline == 'INVALID_AMOUNT' ? 422 : 409);
        }
        return response({
          'id': 'new-operation',
          'status': 'posted',
          'receipt_id': 'new-receipt',
        });
      });
      await tester.pumpWidget(
        host(
          WalletOperationPage(
            api: client,
            walletId: personalId,
            kind: 'transfer',
            homes: [home, otherHome],
          ),
        ),
      );
      await tester.enterText(find.byType(TextField).first, '80');
      await tester.tap(find.text('Confirm simulated operation'));
      await tester.pumpAndSettle();
      expect(find.text('Retry same request'), findsNothing);
      expect(
        tester.widget<TextField>(find.byType(TextField).first).enabled,
        isFalse,
      );
      await tester.ensureVisible(find.text('Start New Transaction'));
      await tester.tap(find.text('Start New Transaction'));
      await tester.pumpAndSettle();
      expect(bodies.length, 1);
      final amountField = tester.widget<TextField>(
        find.byType(TextField).first,
      );
      expect(amountField.enabled, isTrue);
      expect(amountField.controller!.text, isEmpty);
      await tester.tap(find.byType(DropdownButtonFormField<String>));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Point eeeeeeee').last);
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).first, '20.00');
      await tester.ensureVisible(find.text('Confirm simulated operation'));
      await tester.tap(find.text('Confirm simulated operation'));
      await tester.pumpAndSettle();
      expect(bodies.length, 2);
      expect(bodies[0]['destination_wallet_id'], homeId);
      expect(bodies[1]['destination_wallet_id'], otherHome['id']);
      expect(bodies[1]['amount'], '20.00');
      expect(bodies[1]['idempotency_key'], isNot(bodies[0]['idempotency_key']));
      expect(find.textContaining('Success'), findsOneWidget);
      expect(find.text('Start New Transaction'), findsNothing);
      expect(tester.takeException(), isNull);
      client.close();
    });
  }
  for (final status in ['failed', 'rejected']) {
    testWidgets('confirmed $status outcome starts a fresh operation', (
      tester,
    ) async {
      final bodies = <Map<String, Object?>>[];
      final client = api((request) async {
        bodies.add(Map<String, Object?>.from(jsonDecode(request.body) as Map));
        return response({
          'id': 'operation',
          'status': bodies.length == 1 ? status : 'pending',
        });
      });
      await tester.pumpWidget(
        host(
          WalletOperationPage(api: client, walletId: personalId, kind: 'topup'),
        ),
      );
      await tester.enterText(find.byType(TextField).first, '10');
      await tester.tap(find.text('Confirm simulated operation'));
      await tester.pumpAndSettle();
      expect(find.text('Transaction $status'), findsOneWidget);
      expect(find.text('View receipt'), findsNothing);
      await tester.tap(find.text('Start New Transaction'));
      await tester.pumpAndSettle();
      expect(bodies.length, 1);
      await tester.enterText(find.byType(TextField).first, '5');
      await tester.tap(find.text('Confirm simulated operation'));
      await tester.pumpAndSettle();
      expect(bodies[1]['idempotency_key'], isNot(bodies[0]['idempotency_key']));
      expect(find.text('Pending verification'), findsOneWidget);
      expect(find.text('Start New Transaction'), findsNothing);
      client.close();
    });
  }
  testWidgets(
    'uncertain committed transfer retries the same key without a second posting',
    (tester) async {
      final bodies = <String>[];
      final postings = <String>{};
      final client = api((request) async {
        bodies.add(request.body);
        final payload = jsonDecode(request.body) as Map;
        postings.add(payload['idempotency_key'] as String);
        if (bodies.length == 1) {
          throw http.ClientException('Response lost after server commit');
        }
        if (bodies.length == 2) {
          return response({
            'error': {'code': 'AUTH_REQUIRED'},
          }, 401);
        }
        if (bodies.length == 3) {
          return response({
            'error': {'code': 'IDEMPOTENCY_CONFLICT'},
          }, 409);
        }
        if (bodies.length == 4) {
          return response({
            'error': {'code': 'DATABASE_UNAVAILABLE'},
          }, 503);
        }
        return response({
          'id': 'original-operation',
          'status': 'posted',
          'receipt_id': 'original-receipt',
        });
      });
      await tester.pumpWidget(
        host(
          WalletOperationPage(
            api: client,
            walletId: personalId,
            kind: 'transfer',
            homes: const [home],
          ),
        ),
      );
      await tester.enterText(find.byType(TextField).first, '20');
      await tester.tap(find.text('Confirm simulated operation'));
      await tester.pumpAndSettle();
      for (var attempt = 0; attempt < 4; attempt++) {
        expect(find.text('Start New Transaction'), findsNothing);
        expect(
          tester.widget<TextField>(find.byType(TextField).first).enabled,
          isFalse,
        );
        await tester.ensureVisible(find.text('Retry same request'));
        await tester.tap(find.text('Retry same request'));
        await tester.pumpAndSettle();
      }
      expect(bodies.length, 5);
      expect(bodies.toSet().length, 1);
      expect(postings.length, 1);
      expect(find.textContaining('Success'), findsOneWidget);
      expect(find.text('Start New Transaction'), findsNothing);
      client.close();
    },
  );
  testWidgets('double submission while awaiting outcome sends one request', (
    tester,
  ) async {
    final pending = Completer<http.Response>();
    var requests = 0;
    final client = api((request) {
      requests++;
      return pending.future;
    });
    await tester.pumpWidget(
      host(
        WalletOperationPage(api: client, walletId: personalId, kind: 'topup'),
      ),
    );
    await tester.enterText(find.byType(TextField).first, '10');
    await tester.tap(find.text('Confirm simulated operation'));
    await tester.tap(find.text('Confirm simulated operation'));
    await tester.pump();
    expect(requests, 1);
    expect(find.text('Start New Transaction'), findsNothing);
    pending.complete(
      response({'id': 'pending-operation', 'status': 'pending'}),
    );
    await tester.pumpAndSettle();
    expect(find.text('Pending verification'), findsOneWidget);
    expect(requests, 1);
    client.close();
  });
  testWidgets(
    'Owner adjustment reauthenticates without sending password to backend',
    (tester) async {
      final identity = RecentIdentity();
      final client = api((request) async {
        expect(identity.reauthentications, 1);
        expect(request.url.path, '/api/v1/wallets/$homeId/adjustments');
        expect(request.body.contains('fixture-password'), isFalse);
        final body = jsonDecode(request.body) as Map;
        expect(body['reason'], 'Fixture correction');
        return response({
          'id': 'posted',
          'status': 'posted',
          'receipt_id': 'receipt',
        });
      }, identity: identity);
      await tester.pumpWidget(
        host(
          WalletOperationPage(
            api: client,
            walletId: homeId,
            kind: 'adjustment',
          ),
        ),
      );
      await tester.enterText(find.byType(TextField).at(0), '1');
      await tester.enterText(
        find.byType(TextField).at(1),
        'Fixture correction',
      );
      await tester.enterText(find.byType(TextField).at(2), 'fixture-password');
      await tester.ensureVisible(find.text('Confirm simulated operation'));
      await tester.tap(find.text('Confirm simulated operation'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Success'), findsOneWidget);
      expect(find.text('View receipt'), findsOneWidget);
      expect(tester.takeException(), isNull);
      client.close();
    },
  );
  testWidgets('history pagination and committed receipt', (tester) async {
    var calls = 0;
    final client = api((request) async {
      if (request.url.path.contains('/receipts/')) {
        return response({
          'amount_sen': 100,
          'transaction_id': 'tx',
          'receipt_id': 'receipt',
          'status': 'posted',
          'transaction_type': 'transfer',
          'posted_at': '2026-10-27',
          'source_type': 'personal',
          'destination_type': 'home',
          'reason': '',
        });
      }
      calls++;
      expect(
        request.url.queryParameters['cursor'],
        calls == 1 ? null : 'cursor',
      );
      return response({
        'items': calls == 1
            ? [
                {
                  'delta_sen': 100,
                  'transaction_type': 'transfer',
                  'status': 'posted',
                  'posted_at': '2026-10-27',
                  'transaction_id': 'tx',
                  'receipt_id': 'receipt',
                  'reason': '',
                },
              ]
            : <Map<String, Object?>>[],
        'next_cursor': calls == 1 ? 'cursor' : null,
      });
    });
    await tester.pumpWidget(
      host(WalletHistoryPage(api: client, walletId: homeId)),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Load more'));
    await tester.pumpAndSettle();
    expect(calls, 2);
    await tester.tap(find.textContaining('RM1.00'));
    await tester.pumpAndSettle();
    expect(
      find.text('EaZy local test receipt · Simulated funds'),
      findsOneWidget,
    );
    expect(find.text('Successful'), findsOneWidget);
    client.close();
  });
  for (final status in [401, 403, 404]) {
    testWidgets('history $status denial clears rows; retry restarts page one', (
      tester,
    ) async {
      var calls = 0;
      final client = api((request) async {
        calls++;
        if (calls == 2) {
          expect(request.url.queryParameters['cursor'], 'next');
          return response({
            'error': {'code': 'NOT_FOUND'},
          }, status);
        }
        if (calls == 3) {
          expect(request.url.queryParameters['cursor'], isNull);
        }
        return response({
          'items': [
            {
              'id': 'event',
              'delta_sen': calls == 3 ? 200 : 100,
              'transaction_type': 'transfer',
              'status': 'posted',
              'posted_at': '2026-10-28T00:00:00Z',
              'transaction_id': 'tx',
              'receipt_id': 'receipt',
              'reason': '',
            },
          ],
          'next_cursor': calls == 1 ? 'next' : null,
        });
      });
      await tester.pumpWidget(
        host(WalletHistoryPage(api: client, walletId: homeId)),
      );
      await tester.pumpAndSettle();
      expect(find.textContaining('RM1.00'), findsOneWidget);
      await tester.tap(find.text('Load more'));
      await tester.pumpAndSettle();
      expect(find.textContaining('RM1.00'), findsNothing);
      expect(find.text('Reauthorize and restart history'), findsOneWidget);
      expect(find.text('Load more'), findsNothing);
      await tester.pumpAndSettle();
      expect(calls, 2);
      await tester.tap(find.text('Reauthorize and restart history'));
      await tester.pumpAndSettle();
      expect(find.textContaining('RM2.00'), findsOneWidget);
      expect(find.textContaining('RM1.00'), findsNothing);
      expect(calls, 3);
      client.close();
    });
  }
  testWidgets('history network retry keeps rows and retries the same cursor', (
    tester,
  ) async {
    final cursors = <String?>[];
    final client = api((request) async {
      cursors.add(request.url.queryParameters['cursor']);
      if (cursors.length == 2) {
        throw http.ClientException('Temporary transport failure');
      }
      return response({
        'items': [
          {
            'delta_sen': cursors.length == 1 ? 100 : 200,
            'transaction_type': 'transfer',
            'status': 'posted',
            'posted_at': '2026-10-28',
            'transaction_id': 'tx',
            'receipt_id': 'receipt',
            'reason': '',
          },
        ],
        'next_cursor': cursors.length == 1 ? 'next' : null,
      });
    });
    await tester.pumpWidget(
      host(WalletHistoryPage(api: client, walletId: homeId)),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Load more'));
    await tester.pumpAndSettle();
    expect(find.textContaining('RM1.00'), findsOneWidget);
    expect(find.text('Reauthorize and restart history'), findsNothing);
    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();
    expect(cursors, [null, 'next', 'next']);
    expect(find.textContaining('RM1.00'), findsOneWidget);
    expect(find.textContaining('RM2.00'), findsOneWidget);
    expect(find.text('Load more'), findsNothing);
    client.close();
  });
  testWidgets('isolated verifier interface handles rejection', (tester) async {
    var decided = false;
    final client = api((request) async {
      if (request.method == 'POST') {
        expect(request.url.path.endsWith('/reject'), isTrue);
        decided = true;
        return response({'status': 'rejected'});
      }
      return response({
        'items': decided
            ? <Map<String, Object?>>[]
            : [
                {
                  'id': 'operation',
                  'amount_sen': 500,
                  'requester_uid': 'tenant',
                  'destination_wallet_id': personalId,
                  'created_at': '2026-10-27',
                },
              ],
        'next_cursor': null,
      });
    });
    await tester.pumpWidget(host(TestAdminPage(api: client)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Reject'));
    await tester.pumpAndSettle();
    expect(find.text('Request rejected'), findsOneWidget);
    expect(find.text('No requests pending verification.'), findsOneWidget);
    client.close();
  });
}
