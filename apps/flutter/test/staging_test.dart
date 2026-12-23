import 'dart:convert';

import 'package:eazy/app.dart';
import 'package:eazy/auth/firebase_bootstrap.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/management/management.dart';
import 'package:eazy/monitoring/monitoring.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'monitoring_test.dart' show liveData, usageData;

Map<String, String> stagingValues({bool android = false}) => {
  'EAZY_ENV': 'staging',
  'FIREBASE_PROJECT_ID': 'eazy-staging-contract',
  'EAZY_STAGING_PROJECT_ID': 'eazy-staging-contract',
  'EAZY_API_BASE_URL': 'https://api.example.test/api/v1',
  // Construct a synthetic format fixture; no real Firebase configuration.
  'FIREBASE_API_KEY': 'AIza${List.filled(35, 'a').join()}',
  'FIREBASE_APP_ID':
      '1:123456789012:${android ? 'android' : 'web'}:0123456789abcdef',
  'FIREBASE_MESSAGING_SENDER_ID': '123456789012',
  'FIREBASE_AUTH_DOMAIN': 'eazy-staging-contract.firebaseapp.com',
};

Map<String, Object?> healthValues() => {
  'status': 'ok',
  'environment': 'staging',
  'firebase_mode': 'cloud',
  'project_id': 'eazy-staging-contract',
};

http.Response jsonResponse(Object value, [int status = 200]) => http.Response(
  jsonEncode(value),
  status,
  headers: {'content-type': 'application/json'},
);

class FakeIdentity implements IdentityGateway {
  FakeIdentity({this.signedIn = false});
  final bool signedIn;
  int tokens = 0;
  @override
  Stream<AppIdentity?> get changes =>
      Stream.value(signedIn ? const AppIdentity('synthetic-person') : null);
  @override
  Future<String?> idToken() async {
    tokens++;
    return 'synthetic-current-token';
  }

  @override
  Future<void> signIn(String email, String password) async {}
  @override
  Future<void> signOut() async {}
}

class FakeBootstrap implements FirebaseBootstrap {
  final calls = <String>[];
  FirebaseOptions? options;
  String? localWebAuthHost;
  @override
  Future<void> initialize(
    FirebaseOptions value, {
    String? localWebAuthHost,
  }) async {
    calls.add('initialize');
    options = value;
    this.localWebAuthHost = localWebAuthHost;
  }

  @override
  Future<void> authEmulator(String host) async {
    calls.add('auth:$host');
  }

  @override
  Future<void> webSessionOnly() async {
    calls.add('session');
  }

  @override
  void localDatabases(String host) => calls.add('databases:$host');
  @override
  IdentityGateway get identity => FakeIdentity();
}

void main() {
  test(
    'Spark presentation permits only the explicit web tunnel profile',
    () async {
      final values = {
        ...stagingValues(),
        'FIREBASE_PROJECT_ID': 'eazy-staging-4aca4',
        'EAZY_STAGING_PROJECT_ID': 'eazy-staging-4aca4',
        'FIREBASE_AUTH_DOMAIN': 'eazy-staging-4aca4.firebaseapp.com',
        'EAZY_API_BASE_URL':
            'https://example-presentation.trycloudflare.com/api/v1',
        'EAZY_SPARK_TUNNEL': 'true',
        'EAZY_CONTROL_DEMO_ENABLED': 'true',
        'EAZY_ANALYSIS_ENABLED': 'true',
      };
      final config = StagingEnvironment(values);
      expect(config.sparkTunnel, isTrue);
      expect(config.sparkLocal, isFalse);
      expect(config.simulationEnabled, isTrue);
      expect(config.accountRegistrationEnabled, isFalse);
      final sdk = FakeBootstrap();
      await bootstrapFirebase(config, sdk, isWeb: true, isAndroid: false);
      expect(sdk.calls, ['initialize', 'session']);
      await expectLater(
        bootstrapFirebase(
          config,
          FakeBootstrap(),
          isWeb: false,
          isAndroid: true,
        ),
        throwsArgumentError,
      );
      for (final invalid in [
        {'EAZY_API_BASE_URL': 'https://another.example/api/v1'},
        {
          'EAZY_API_BASE_URL':
              'https://example.trycloudflare.com.evil.test/api/v1',
        },
        {'EAZY_API_BASE_URL': 'http://example.trycloudflare.com/api/v1'},
        {'EAZY_API_BASE_URL': 'https://example.trycloudflare.com:444/api/v1'},
        {'EAZY_ACCOUNT_REGISTRATION_ENABLED': 'true'},
        {'EAZY_SPARK_LOCAL': 'true'},
        {'EAZY_SPARK_CA_CERTIFICATE': 'YQ=='},
        {'FIREBASE_PROJECT_ID': 'eazy-1d9af'},
        {'FIREBASE_APP_ID': '1:123456789012:android:0123456789abcdef'},
      ]) {
        expect(
          () => StagingEnvironment({...values, ...invalid}),
          throwsArgumentError,
        );
      }
    },
  );

  test('Spark retries a transient read but never replays a mutation', () async {
    final spark = StagingEnvironment({
      ...stagingValues(android: true),
      'FIREBASE_PROJECT_ID': 'eazy-staging-4aca4',
      'EAZY_STAGING_PROJECT_ID': 'eazy-staging-4aca4',
      'FIREBASE_AUTH_DOMAIN': 'eazy-staging-4aca4.firebaseapp.com',
      'EAZY_API_BASE_URL': 'https://192.168.0.2:18443/api/v1',
      'EAZY_SPARK_LOCAL': 'true',
      'EAZY_SPARK_CA_CERTIFICATE': 'YQ==',
    });
    var reads = 0;
    var writes = 0;
    var healthChecks = 0;
    final api = ApiClient(
      spark,
      FakeIdentity(),
      client: MockClient((request) async {
        if (request.url.path.endsWith('/health')) {
          healthChecks++;
          return jsonResponse({
            ...healthValues(),
            'project_id': spark.projectId,
          });
        }
        if (request.method == 'POST') {
          writes++;
          throw http.ClientException('Connection lost');
        }
        reads++;
        if (reads == 1) throw http.ClientException('Connection lost');
        return jsonResponse({'items': <Object?>[], 'next_cursor': null});
      }),
    );
    expect(await api.records('properties'), isEmpty);
    expect(reads, 2);
    expect(healthChecks, 2);
    await expectLater(
      api.request('POST', 'properties'),
      throwsA(isA<ApiFailure>()),
    );
    expect(writes, 1);
    api.close();
  });

  test('Spark staging is pinned to the test project and private TLS API', () {
    final values = {
      ...stagingValues(android: true),
      'FIREBASE_PROJECT_ID': 'eazy-staging-4aca4',
      'EAZY_STAGING_PROJECT_ID': 'eazy-staging-4aca4',
      'FIREBASE_AUTH_DOMAIN': 'eazy-staging-4aca4.firebaseapp.com',
      'EAZY_API_BASE_URL': 'https://192.168.0.2:18443/api/v1',
      'EAZY_SPARK_LOCAL': 'true',
      'EAZY_SPARK_CA_CERTIFICATE': 'YQ==',
      'EAZY_CONTROL_DEMO_ENABLED': 'true',
      'EAZY_ANALYSIS_ENABLED': 'true',
    };
    final spark = StagingEnvironment(values);
    expect(spark.sparkLocal, isTrue);
    expect(spark.simulationEnabled, isTrue);
    expect(spark.controlDemoEnabled, isTrue);
    expect(spark.analysisEnabled, isTrue);
    expect(StagingEnvironment(stagingValues()).simulationEnabled, isFalse);
    expect(
      () => StagingEnvironment({
        ...values,
        'EAZY_API_BASE_URL': 'https://api.example.test/api/v1',
      }),
      throwsArgumentError,
    );
    expect(
      () => StagingEnvironment({
        ...values,
        'EAZY_API_BASE_URL': 'http://192.168.0.2:18443/api/v1',
      }),
      throwsArgumentError,
    );
    expect(
      () =>
          StagingEnvironment({...values}..remove('EAZY_SPARK_CA_CERTIFICATE')),
      throwsArgumentError,
    );
    expect(
      () =>
          StagingEnvironment({...values, 'FIREBASE_PROJECT_ID': 'eazy-1d9af'}),
      throwsArgumentError,
    );
  });

  test('explicit profiles accept Staging and preserve Local defaults', () {
    final config = AppEnvironment.fromValues(stagingValues());
    expect(config, isA<StagingEnvironment>());
    expect(config.isStaging, isTrue);
    expect(config.apiBase.toString(), 'https://api.example.test/api/v1');
    final local = AppEnvironment.fromValues({}) as LocalEnvironment;
    expect(local.name, 'development');
    expect(local.emulatorHost, 'localhost');
    expect(local.projectId, 'demo-eazy-local');
    expect(local.apiBase.toString(), 'http://localhost:8000/api/v1');
    expect(
      () => AppEnvironment.fromValues({'EAZY_ENV': 'production'}),
      throwsArgumentError,
    );
    expect(
      () => AppEnvironment.fromValues({'EAZY_EMULATOR_HOST': ''}),
      throwsArgumentError,
    );
  });

  test('missing Staging values never fall back to demo or localhost', () {
    for (final key in stagingValues().keys) {
      final values = stagingValues()..remove(key);
      expect(
        () => StagingEnvironment(values),
        throwsArgumentError,
        reason: key,
      );
    }
  });

  test('reject malformed HTTPS destinations and Firebase pins', () {
    for (final url in [
      '',
      'http://api.example.test/api/v1',
      'https://localhost/api/v1',
      'https://127.0.0.1/api/v1',
      'https://10.0.2.2/api/v1',
      'https://api.local/api/v1',
      'https://api.localhost/api/v1',
      'https://api.example.test:8443/api/v1',
      'https://api.example.test:/api/v1',
      'https://user@api.example.test/api/v1',
      'https://api.example.test/api/v1?',
      'https://api.example.test/api/v1#',
      'https://api.example.test/api/v1/',
      'https://api.exa\nmple.test/api/v1',
    ]) {
      expect(
        () =>
            StagingEnvironment({...stagingValues(), 'EAZY_API_BASE_URL': url}),
        throwsArgumentError,
        reason: url,
      );
    }
    for (final change in <Map<String, String>>[
      {'EAZY_STAGING_PROJECT_ID': 'different-project'},
      {
        'FIREBASE_PROJECT_ID': 'demo-eazy-local',
        'EAZY_STAGING_PROJECT_ID': 'demo-eazy-local',
      },
      {'FIREBASE_AUTH_DOMAIN': 'unapproved.example.test'},
      {'FIREBASE_APP_ID': '1:999999999999:web:0123456789abcdef'},
      {'FIREBASE_API_KEY': 'demo-api-key'},
      {'EAZY_EMULATOR_HOST': ''},
      {'EAZY_USE_EMULATORS': 'false'},
      {'FIREBASE_AUTH_EMULATOR_HOST': ''},
    ]) {
      expect(
        () => StagingEnvironment({...stagingValues(), ...change}),
        throwsArgumentError,
      );
    }
  });

  test(
    'Staging Web and Android bootstrap initialize Auth without emulators',
    () async {
      for (final android in [false, true]) {
        final sdk = FakeBootstrap();
        await bootstrapFirebase(
          StagingEnvironment(stagingValues(android: android)),
          sdk,
          isWeb: !android,
          isAndroid: android,
        );
        expect(sdk.calls, android ? ['initialize'] : ['initialize', 'session']);
        expect(sdk.options!.projectId, 'eazy-staging-contract');
        expect(sdk.options!.databaseURL, isNull);
        expect(sdk.options!.appId, contains(android ? ':android:' : ':web:'));
        expect(sdk.localWebAuthHost, isNull);
      }
    },
  );

  test('wrong platform fails before Firebase initialization', () async {
    final sdk = FakeBootstrap();
    for (final platform in [(false, true), (false, false)]) {
      await expectLater(
        bootstrapFirebase(
          StagingEnvironment(stagingValues()),
          sdk,
          isWeb: platform.$1,
          isAndroid: platform.$2,
        ),
        throwsArgumentError,
      );
    }
    expect(sdk.calls, isEmpty);
  });

  test(
    'Local bootstrap retains Auth, Firestore and RTDB emulator wiring',
    () async {
      for (final android in [false, true]) {
        final sdk = FakeBootstrap();
        await bootstrapFirebase(
          LocalEnvironment(),
          sdk,
          isWeb: !android,
          isAndroid: android,
        );
        expect(sdk.calls, [
          'initialize',
          'auth:localhost',
          if (!android) 'session',
          'databases:localhost',
        ]);
        expect(sdk.options!.projectId, 'demo-eazy-local');
        expect(sdk.localWebAuthHost, android ? isNull : 'localhost');
        expect(
          sdk.options!.databaseURL,
          'http://localhost:9000?ns=demo-eazy-local',
        );
      }
    },
  );

  test('health mismatch blocks tokens and business requests', () async {
    for (final change in <Map<String, Object?>>[
      {'environment': 'development'},
      {'environment': null},
      {'firebase_mode': 'emulators'},
      {'project_id': 'other-project'},
      {'status': 'failed'},
    ]) {
      final identity = FakeIdentity();
      final api = ApiClient(
        StagingEnvironment(stagingValues()),
        identity,
        client: MockClient((request) async {
          expect(request.url.path, '/api/v1/health');
          expect(request.headers.containsKey('Authorization'), isFalse);
          return jsonResponse({...healthValues(), ...change});
        }),
      );
      await expectLater(api.me(), throwsA(isA<ApiFailure>()));
      expect(identity.tokens, 0);
      api.close();
    }
  });

  test('failed or redirected health never releases a token', () async {
    for (final response in [
      jsonResponse({}, 302),
      jsonResponse({}, 503),
      http.Response('not JSON', 200),
    ]) {
      final identity = FakeIdentity();
      final api = ApiClient(
        StagingEnvironment(stagingValues()),
        identity,
        client: MockClient((request) async {
          expect(request.url.path, '/api/v1/health');
          expect(request.followRedirects, isFalse);
          return response;
        }),
      );
      await expectLater(api.me(), throwsA(isA<ApiFailure>()));
      expect(identity.tokens, 0);
      api.close();
    }
  });

  test(
    'each authenticated Staging request rechecks health and uses current token',
    () async {
      final identity = FakeIdentity();
      bool mismatch = false;
      int business = 0;
      final api = ApiClient(
        StagingEnvironment(stagingValues()),
        identity,
        client: MockClient((request) async {
          expect(request.followRedirects, isFalse);
          if (request.url.path.endsWith('/health')) {
            return jsonResponse({
              ...healthValues(),
              if (mismatch) 'environment': 'test',
            });
          }
          business++;
          expect(
            request.headers['Authorization'],
            'Bearer synthetic-current-token',
          );
          return jsonResponse({'uid': 'synthetic-owner', 'role': 'OWNER'});
        }),
      );
      expect((await api.me()).role, 'OWNER');
      mismatch = true;
      await expectLater(api.me(), throwsA(isA<ApiFailure>()));
      expect(business, 1);
      expect(identity.tokens, 1);
      api.close();
    },
  );

  test(
    'Staging finance controls fail closed before token or network',
    () async {
      final identity = FakeIdentity();
      final api = ApiClient(
        StagingEnvironment(stagingValues()),
        identity,
        client: MockClient(
          (_) async => throw StateError('No network expected'),
        ),
      );
      for (final path in [
        'wallets/personal',
        'wallets/transfers',
        'financial/receipts/id',
        'admin/topup-requests',
      ]) {
        await expectLater(
          api.request('POST', path),
          throwsA(
            isA<ApiFailure>().having(
              (error) => error.code,
              'code',
              'SIMULATION_DISABLED',
            ),
          ),
        );
      }
      expect(identity.tokens, 0);
      api.close();
    },
  );

  test('Local health rejects explicit Staging cross-wiring', () async {
    final api = ApiClient(
      LocalEnvironment(),
      FakeIdentity(),
      client: MockClient(
        (_) async => jsonResponse({
          ...healthValues(),
          'firebase_mode': 'emulators',
          'project_id': 'demo-eazy-local',
        }),
      ),
    );
    await expectLater(api.health(), throwsA(isA<ApiFailure>()));
    api.close();
  });

  testWidgets(
    'Staging shell and sign-in show truthful mode and disable test admin',
    (tester) async {
      final identity = FakeIdentity();
      final api = ApiClient(
        StagingEnvironment(stagingValues()),
        identity,
        client: MockClient((_) async => jsonResponse(healthValues())),
      );
      await tester.pumpWidget(EaZyApp(identity: identity, api: api));
      await tester.pumpAndSettle();
      expect(find.text('EaZy · STAGING · Finance disabled'), findsOneWidget);
      expect(find.text('Staging sign-in'), findsOneWidget);
      expect(find.text('Emulator sign-in'), findsNothing);
      expect(find.text('Both'), findsNothing);
      Navigator.of(tester.element(find.text('Staging sign-in')))
          .pushNamed('/test-admin');
      await tester.pumpAndSettle();
      expect(find.text('Finance unavailable'), findsOneWidget);
      expect(find.text('Approve'), findsNothing);
      api.close();
    },
  );

  for (final role in ['OWNER', 'TENANT']) {
    testWidgets(
      'Staging $role management preserves scoped actions and hides wallets',
      (tester) async {
        final identity = FakeIdentity(signedIn: true);
        final api = ApiClient(
          StagingEnvironment(stagingValues()),
          identity,
          client: MockClient((request) async {
            if (request.url.path.endsWith('/health')) {
              return jsonResponse(healthValues());
            }
            if (request.url.path.endsWith('/me')) {
              return jsonResponse({'uid': 'synthetic-person', 'role': role});
            }
            return jsonResponse({
              'items': <Map<String, Object?>>[],
              'next_cursor': null,
            });
          }),
        );
        await tester.pumpWidget(EaZyApp(identity: identity, api: api));
        await tester.pumpAndSettle();
        expect(find.text('Add Property'), findsOneWidget);
        expect(find.text('Wallets'), findsNothing);
        expect(find.text('Home Wallet'), findsNothing);
        expect(find.text('My Wallet'), findsNothing);
        expect(tester.takeException(), isNull);
        api.close();
      },
    );
  }

  testWidgets(
    'Staging denied scope clears previously visible property records',
    (tester) async {
      bool denied = false;
      final api = ApiClient(
        StagingEnvironment(stagingValues()),
        FakeIdentity(),
        client: MockClient((request) async {
          if (request.url.path.endsWith('/health')) {
            return jsonResponse(healthValues());
          }
          return denied
              ? jsonResponse({
                  'error': {'code': 'NOT_FOUND'},
                }, 404)
              : jsonResponse({
                  'items': [
                    {
                      'id': 'property',
                      'name': 'Scoped property',
                      'address': 'Synthetic',
                    },
                  ],
                  'next_cursor': null,
                });
        }),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ManagementHome(
              api: api,
              profile: const IdentityProfile('synthetic-tenant', 'TENANT'),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Scoped property'), findsOneWidget);
      denied = true;
      await tester.tap(find.text('Refresh properties'));
      await tester.pumpAndSettle();
      expect(find.text('Scoped property'), findsNothing);
      expect(
        find.text('Access denied or resource no longer available.'),
        findsOneWidget,
      );
      api.close();
    },
  );

  for (final source in ['empty', 'simulator', 'unknown']) {
    testWidgets('Staging $source monitoring does not imply physical readings', (
      tester,
    ) async {
      final live = liveData(empty: source == 'empty');
      if (source == 'simulator') {
        (live['latest'] as Map<String, Object?>)['provenance'] =
            'LOCAL_SIMULATOR';
      }
      final api = ApiClient(
        StagingEnvironment(stagingValues()),
        FakeIdentity(),
        client: MockClient((request) async {
          if (request.url.path.endsWith('/health')) {
            return jsonResponse(healthValues());
          }
          return jsonResponse(
            request.url.path.endsWith('/live')
                ? live
                : usageData(empty: source == 'empty'),
          );
        }),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: MonitoringPage(api: api, pointId: 'point'),
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.textContaining(
          source == 'empty'
              ? 'No sensor readings available'
              : source == 'simulator'
              ? 'SIMULATION'
              : 'Unverified data source',
        ),
        findsOneWidget,
      );
      if (source == 'empty') {
        expect(find.text('Unknown V'), findsOneWidget);
        expect(find.text('0 V'), findsNothing);
      }
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    });
  }
}
