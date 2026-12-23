import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import 'app.dart';
import 'auth/firebase_bootstrap.dart';
import 'core/api_client.dart';
import 'core/environment.dart';
import 'notifications/push_client.dart';
import 'startup.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(
    SecureStartup(
      initialize: () async {
        // Validate all destinations before any Firebase app/client is initialized.
        final config = AppEnvironment.fromDefines();
        if (config.sparkTunnel &&
            (!kIsWeb || Uri.base.origin != config.apiBase.origin)) {
          throw ArgumentError(
            'Open EaZy from its configured HTTPS presentation origin.',
          );
        }
        final identity = await bootstrapFirebase(
          config,
          SdkFirebaseBootstrap(),
          isWeb: kIsWeb,
          isAndroid: !kIsWeb && defaultTargetPlatform == TargetPlatform.android,
        );
        final api = ApiClient(config, identity);
        configureSparkPush(api, identity);
        return EaZyApp(identity: identity, api: api);
      },
    ),
  );
}
