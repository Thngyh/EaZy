import 'dart:async';

import 'package:eazy/startup.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets(
    'pending initialization shows progress before exposing application routes',
    (tester) async {
      final ready = Completer<Widget>();
      var calls = 0;
      await tester.pumpWidget(
        SecureStartup(
          initialize: () {
            calls++;
            return ready.future;
          },
        ),
      );
      await tester.pump();
      expect(find.text('Loading…'), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
      expect(find.text('Authenticated workspace'), findsNothing);
      ready.complete(
        const MaterialApp(
          home: Scaffold(body: Text('Authenticated workspace')),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Authenticated workspace'), findsOneWidget);
      expect(find.text('Loading…'), findsNothing);
      expect(calls, 1);
      await tester.pumpWidget(const SizedBox());
    },
  );
  for (final synchronous in [true, false]) {
    testWidgets(
      'initialization failure is visible and sanitized without retry $synchronous',
      (tester) async {
        var calls = 0;
        await tester.pumpWidget(
          SecureStartup(
            initialize: () {
              calls++;
              if (synchronous) throw StateError('private-bootstrap-diagnostic');
              return Future<Widget>.error(
                StateError('private-bootstrap-diagnostic'),
              );
            },
          ),
        );
        await tester.pumpAndSettle();
        expect(
          find.text(
            'Startup failed. Check the selected environment configuration and authentication service.',
          ),
          findsOneWidget,
        );
        expect(
          find.textContaining('private-bootstrap-diagnostic'),
          findsNothing,
        );
        expect(find.byType(CircularProgressIndicator), findsNothing);
        expect(calls, 1);
        expect(tester.takeException(), isNull);
        await tester.pumpWidget(const SizedBox());
      },
    );
  }
  testWidgets('pending startup does not consume an initial account deep link', (
    tester,
  ) async {
    tester.binding.platformDispatcher.defaultRouteNameTestValue = '/account';
    addTearDown(
      tester.binding.platformDispatcher.clearDefaultRouteNameTestValue,
    );
    final ready = Completer<Widget>();
    await tester.pumpWidget(SecureStartup(initialize: () => ready.future));
    await tester.pump();
    expect(find.text('Loading…'), findsOneWidget);
    expect(find.byType(Navigator), findsNothing);
    ready.complete(
      MaterialApp(
        routes: {
          '/': (_) => const Scaffold(body: Text('Overview destination')),
          '/account': (_) => const Scaffold(body: Text('Account destination')),
        },
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Account destination'), findsOneWidget);
    expect(find.text('Overview destination'), findsNothing);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
  });
}
