import 'dart:convert';

import 'package:eazy/app.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

class TestIdentity implements IdentityGateway {
  @override
  Stream<AppIdentity?> get changes => Stream.value(null);
  @override
  Future<String?> idToken() async => 'fixture-only-token';
  @override
  Future<void> signIn(String email, String password) async {}
  @override
  Future<void> signOut() async {}
}

void main() {
  test(
    'rejects cloud endpoints and nonlocal configurations before startup',
    () {
      expect(() => LocalEnvironment(name: 'production'), throwsArgumentError);
      expect(
        () => LocalEnvironment(projectId: 'real-project'),
        throwsArgumentError,
      );
      expect(
        () => LocalEnvironment(apiUrl: 'https://example.com/api/v1'),
        throwsArgumentError,
      );
      expect(
        () => LocalEnvironment(
          apiUrl: 'http://localhost:8000/api/v1?token=secret',
        ),
        throwsArgumentError,
      );
      expect(
        () => LocalEnvironment(emulatorHost: 'example.com'),
        throwsArgumentError,
      );
    },
  );

  test(
    'API retains version prefix and sends a current Firebase token',
    () async {
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient((request) async {
          expect(request.url.toString(), 'http://localhost:8000/api/v1/me');
          expect(request.headers['Authorization'], 'Bearer fixture-only-token');
          return http.Response(
            jsonEncode({'uid': 'fixture', 'role': 'TENANT'}),
            200,
          );
        }),
      );
      expect((await api.me()).role, 'TENANT');
      api.close();
    },
  );

  test(
    'unexpected role or unauthorized API response cannot grant access',
    () async {
      for (final status in [200, 401]) {
        final api = ApiClient(
          LocalEnvironment(),
          TestIdentity(),
          client: MockClient(
            (request) async => http.Response(
              jsonEncode({'uid': 'fixture', 'role': 'BOTH'}),
              status,
            ),
          ),
        );
        await expectLater(api.me(), throwsA(isA<ApiFailure>()));
        api.close();
      }
    },
  );

  testWidgets(
    'shell keeps the approved theme and labels unimplemented features',
    (tester) async {
      final api = ApiClient(
        LocalEnvironment(),
        TestIdentity(),
        client: MockClient(
          (request) async => http.Response(
            jsonEncode({
              'status': 'ok',
              'firebase_mode': 'emulators',
              'project_id': 'demo-eazy-local',
            }),
            200,
          ),
        ),
      );
      await tester.pumpWidget(EaZyApp(identity: TestIdentity(), api: api));
      await tester.pumpAndSettle();
      expect(find.text('Stage 1 · local foundation'), findsOneWidget);
      final context = tester.element(find.byType(Scaffold).first);
      expect(Theme.of(context).useMaterial3, isTrue);
      expect(Theme.of(context).scaffoldBackgroundColor, EaZyColors.warm);
      await tester.tap(find.text('Planned'));
      await tester.pumpAndSettle();
      expect(find.text('Not yet implemented'), findsOneWidget);
      expect(find.text('Transfer'), findsNothing);
      api.close();
    },
  );

  testWidgets('narrow shell exposes local sign-in without a role switch', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(390, 720);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final api = ApiClient(
      LocalEnvironment(),
      TestIdentity(),
      client: MockClient(
        (request) async => http.Response(
          jsonEncode({
            'status': 'ok',
            'firebase_mode': 'emulators',
            'project_id': 'demo-eazy-local',
          }),
          200,
        ),
      ),
    );
    await tester.pumpWidget(EaZyApp(identity: TestIdentity(), api: api));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Identity'));
    await tester.pumpAndSettle();
    expect(find.text('Emulator sign-in'), findsOneWidget);
    expect(find.text('Both'), findsNothing);
    expect(tester.takeException(), isNull);
    api.close();
  });
}
