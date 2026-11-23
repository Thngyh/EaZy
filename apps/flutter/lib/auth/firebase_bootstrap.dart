import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_database/firebase_database.dart';

import '../core/environment.dart';
import 'firebase_identity_gateway.dart';
import 'identity_gateway.dart';

// Injectable boundary: contract tests never initialize a real Firebase client.
abstract interface class FirebaseBootstrap {
  Future<void> initialize(FirebaseOptions options);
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
  @override
  Future<void> initialize(FirebaseOptions options) async {
    await Firebase.initializeApp(options: options);
  }

  @override
  Future<void> authEmulator(String host) => FirebaseAuth.instance
      .useAuthEmulator(host, 9099, automaticHostMapping: false);

  @override
  Future<void> webSessionOnly() =>
      FirebaseAuth.instance.setPersistence(Persistence.NONE);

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
