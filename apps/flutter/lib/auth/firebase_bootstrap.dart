import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_database/firebase_database.dart';

import '../core/environment.dart';
import 'firebase_identity_gateway.dart';
import 'identity_gateway.dart';
import 'web_emulator_stub.dart'
    if (dart.library.js_interop) 'web_emulator.dart'
    as web_emulator;

// Injectable boundary: contract tests never initialize a real Firebase client.
abstract interface class FirebaseBootstrap {
  Future<void> initialize(FirebaseOptions options, {String? localWebAuthHost});
  Future<void> authEmulator(String host);
  Future<void> webSessionOnly();
  void localDatabases(String host);
  IdentityGateway get identity;
}

Future<IdentityGateway> bootstrapFirebase(
  AppEnvironment config,
  FirebaseBootstrap sdk, {
  required bool isWeb,
  required bool isAndroid,
}) async {
  if (config is StagingEnvironment) {
    if (config.sparkTunnel && !isWeb) {
      throw ArgumentError('The presentation tunnel is limited to Web.');
    }
    final platform = isWeb
        ? 'web'
        : isAndroid
        ? 'android'
        : null;
    if (platform == null || !config.appId.contains(':$platform:')) {
      throw ArgumentError('Staging Firebase app ID must match Web or Android.');
    }
    await sdk.initialize(
      FirebaseOptions(
        apiKey: config.apiKey,
        appId: config.appId,
        messagingSenderId: config.messagingSenderId,
        projectId: config.projectId,
        authDomain: config.authDomain,
      ),
    );
    if (isWeb) {
      await sdk.webSessionOnly();
    }
  } else if (config is LocalEnvironment) {
    await sdk.initialize(
      FirebaseOptions(
        apiKey: 'demo-api-key', // Local-only placeholder, never a real API key.
        appId: isWeb
            ? '1:000000000000:web:0000000000000000000000'
            : '1:000000000000:android:0000000000000000',
        messagingSenderId: '000000000000',
        projectId: config.projectId,
        databaseURL:
            'http://${config.emulatorHost}:9000?ns=${config.projectId}',
      ),
      localWebAuthHost: isWeb ? config.emulatorHost : null,
    );
    await sdk.authEmulator(config.emulatorHost);
    if (isWeb) {
      await sdk.webSessionOnly();
    }
    sdk.localDatabases(config.emulatorHost);
  } else {
    throw ArgumentError('Unsupported environment.');
  }
  return sdk.identity;
}

class SdkFirebaseBootstrap implements FirebaseBootstrap {
  bool _localWebPrepared = false;
  @override
  Future<void> initialize(
    FirebaseOptions options, {
    String? localWebAuthHost,
  }) async {
    // FlutterFire waits for Auth restoration inside initializeApp. Connect the
    // real Web SDK first, synchronously after initializeAuth, before that wait.
    if (localWebAuthHost != null) {
      await web_emulator.prepare(options, localWebAuthHost);
    }
    await Firebase.initializeApp(options: options);
    if (localWebAuthHost != null) {
      web_emulator.verify();
      _localWebPrepared = true;
    }
  }

  @override
  Future<void> authEmulator(String host) async {
    if (_localWebPrepared) {
      // Calling connectAuthEmulator again after restoration is not supported.
      web_emulator.verify();
      return;
    }
    await FirebaseAuth.instance.useAuthEmulator(
      host,
      9099,
      automaticHostMapping: false,
    );
  }

  @override
  Future<void> webSessionOnly() => configureWebSession(FirebaseAuth.instance);

  @override
  void localDatabases(String host) {
    FirebaseFirestore.instance.settings = const Settings(
      persistenceEnabled: false,
    );
    FirebaseFirestore.instance.useFirestoreEmulator(
      host,
      8081,
      automaticHostMapping: false,
    );
    FirebaseDatabase.instance.useDatabaseEmulator(
      host,
      9000,
      automaticHostMapping: false,
    );
  }

  @override
  IdentityGateway get identity =>
      FirebaseIdentityGateway(FirebaseAuth.instance);
}

// Web reloads retain this tab session; closing the tab or signing out clears it.
Future<void> configureWebSession(FirebaseAuth auth) =>
    auth.setPersistence(Persistence.SESSION);
