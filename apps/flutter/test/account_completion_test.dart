import 'package:eazy/core/api_client.dart';
import 'package:eazy/app.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/product/product_shell.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';

import 'foundation_test.dart' show TestIdentity;
import 'product_test.dart' show fixture, host, viewport;
import 'staging_test.dart' show stagingValues;
import 'account_ui_support.dart';

class ObservedIdentity extends AccountFixture {
  int subscriptions = 0;
  @override
  Stream<AppIdentity?> get changes {
    subscriptions++;
    return super.changes;
  }
}

void main() {
  testWidgets(
    'resize preserves the account route and a new boundary receives its initial identity',
    (tester) async {
      viewport(tester, 1280);
      final identity = ObservedIdentity()
        ..current = const AppIdentity('account-person')
        ..verified = true
        ..role = 'OWNER';
      addTearDown(identity.close);
      final api = ApiClient(
        LocalEnvironment(name: 'test'),
        identity,
        client: accountBackend(identity),
      );
      addTearDown(api.close);
      await tester.pumpWidget(EaZyApp(identity: identity, api: api));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('desktop-menu')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('nav-account')));
      await tester.pumpAndSettle();
      expect(find.text('My Profile'), findsOneWidget);
      expect(identity.subscriptions, 1);
      tester.view.physicalSize = const Size(1279, 1000);
      await tester.pumpAndSettle();
      expect(find.text('My Profile'), findsOneWidget);
      expect(identity.subscriptions, 1);
      tester
          .state<NavigatorState>(find.byType(Navigator).first)
          .pushNamed('/account');
      await tester.pumpAndSettle();
      expect(find.text('My Profile'), findsOneWidget);
      expect(identity.subscriptions, 2);
    },
  );
  testWidgets('initial account URL restores the authorized account route', (
    tester,
  ) async {
    viewport(tester, 1280);
    tester.platformDispatcher.defaultRouteNameTestValue = '/account';
    addTearDown(tester.platformDispatcher.clearDefaultRouteNameTestValue);
    final identity = AccountFixture()
      ..current = const AppIdentity('account-person')
      ..verified = true
      ..role = 'OWNER';
    addTearDown(identity.close);
    final api = ApiClient(
      LocalEnvironment(name: 'test'),
      identity,
      client: accountBackend(identity),
    );
    addTearDown(api.close);
    await tester.pumpWidget(EaZyApp(identity: identity, api: api));
    await tester.pumpAndSettle();
    expect(find.text('My Profile'), findsOneWidget);
    expect(find.text('Open your workspace'), findsNothing);
  });
  for (final role in ['OWNER', 'TENANT']) {
    testWidgets(
      '$role account navigation remains exposed beside nested routes',
      (tester) async {
        viewport(tester, 1280);
        final semantics = tester.ensureSemantics();
        try {
          final api = ApiClient(
            StagingEnvironment(stagingValues()),
            TestIdentity(),
            client: MockClient((request) async => fixture(request, role)),
          );
          addTearDown(api.close);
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
          final labels = <String>[];
          void visit(SemanticsNode node) {
            labels.add(node.getSemanticsData().label);
            node.visitChildren((child) {
              visit(child);
              return true;
            });
          }

          await tester.tap(find.byTooltip('Menu'));
          await tester.pumpAndSettle();
          await tester.tap(find.byKey(const ValueKey('nav-account')));
          await tester.pumpAndSettle();
          visit(tester.getSemantics(find.byType(ProductShell)));
          expect(find.byTooltip('Menu'), findsOneWidget);
          expect(
            labels.any((label) => label.split('\n').contains('Account')),
            isTrue,
          );
          expect(
            labels.any((label) => label.split('\n').contains('Log Out')),
            isTrue,
          );
        } finally {
          semantics.dispose();
        }
      },
    );
  }
}
