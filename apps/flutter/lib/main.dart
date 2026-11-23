import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import 'app.dart';
import 'auth/firebase_bootstrap.dart';
import 'core/api_client.dart';
import 'core/environment.dart';
import 'design/states.dart';
import 'design/theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    // Validate all destinations before any Firebase app/client is initialized.
    final config = AppEnvironment.fromDefines();
    final identity = await bootstrapFirebase(
      config,
      SdkFirebaseBootstrap(),
      isWeb: kIsWeb,
      isAndroid: !kIsWeb && defaultTargetPlatform == TargetPlatform.android,
    );
    runApp(EaZyApp(identity: identity, api: ApiClient(config, identity)));
  } catch (_) {
    runApp(
      MaterialApp(
        theme: eazyTheme(),
        home: const Scaffold(
          body: ErrorView(
            message: 'Startup failed. Check the selected environment configuration and authentication service.',
          ),
        ),
      ),
    );
  }
}
