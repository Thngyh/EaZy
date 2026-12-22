import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import 'app.dart';
import 'auth/firebase_bootstrap.dart';
import 'core/api_client.dart';
import 'core/environment.dart';
import 'startup.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(
    SecureStartup(
      initialize: () async {
        // Validate all destinations before any Firebase app/client is initialized.
        final config = AppEnvironment.fromDefines();
        final identity = await bootstrapFirebase(
          config,
          SdkFirebaseBootstrap(),
          isWeb: kIsWeb,
          isAndroid: !kIsWeb && defaultTargetPlatform == TargetPlatform.android,
        );
        return EaZyApp(identity: identity, api: ApiClient(config, identity));
      },
    ),
  );
}
