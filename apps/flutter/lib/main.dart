import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_database/firebase_database.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'app.dart';
import 'auth/firebase_identity_gateway.dart';
import 'core/api_client.dart';
import 'core/environment.dart';
import 'design/states.dart';
import 'design/theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    // Validate all destinations before any Firebase app/client is initialized.
    final config = LocalEnvironment.fromDefines();
    await Firebase.initializeApp(
      options: FirebaseOptions(
        apiKey:
            'demo-api-key', // Emulator placeholder; not a real Firebase API key.
        appId: kIsWeb
            ? '1:000000000000:web:0000000000000000000000'
            : '1:000000000000:android:0000000000000000',
        messagingSenderId: '000000000000',
        projectId: config.projectId,
        databaseURL:
            'http://${config.emulatorHost}:9000?ns=${config.projectId}',
      ),
    );
    await FirebaseAuth.instance.useAuthEmulator(
      config.emulatorHost,
      9099,
      automaticHostMapping: false,
    );
    if (kIsWeb) {
      await FirebaseAuth.instance.setPersistence(Persistence.NONE);
    }
    FirebaseFirestore.instance.settings = const Settings(
      persistenceEnabled: false,
    );
    FirebaseFirestore.instance.useFirestoreEmulator(
      config.emulatorHost,
      8081,
      automaticHostMapping: false,
    );
    FirebaseDatabase.instance.useDatabaseEmulator(
      config.emulatorHost,
      9000,
      automaticHostMapping: false,
    );
    final identity = FirebaseIdentityGateway(FirebaseAuth.instance);
    runApp(EaZyApp(identity: identity, api: ApiClient(config, identity)));
  } on Exception {
    runApp(
      MaterialApp(
        theme: eazyTheme(),
        home: const Scaffold(
          body: ErrorView(
            message:
                'Local startup failed. Check emulator-only configuration and Firebase services.',
          ),
        ),
      ),
    );
  }
}
