import 'package:flutter/material.dart';

import 'design/states.dart';
import 'design/theme.dart';
import 'design/scroll_behavior.dart';

/// UI-only progress boundary around one original Firebase initialization attempt.
/// No retry, timeout, identity substitute or protected application route is added.
class SecureStartup extends StatefulWidget {
  const SecureStartup({required this.initialize, super.key});
  final Future<Widget> Function() initialize;

  @override
  State<SecureStartup> createState() => _SecureStartupState();
}

class _SecureStartupState extends State<SecureStartup> {
  late final Future<Widget> application;

  @override
  void initState() {
    super.initState();
    application = observeRequest(Future<Widget>.sync(widget.initialize));
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<Widget>(
    future: application,
    builder: (context, snapshot) {
      if (snapshot.connectionState == ConnectionState.done &&
          !snapshot.hasError) {
        return snapshot.data!;
      }
      return MaterialApp(
        theme: eazyTheme(),
        scrollBehavior: const EaZyScrollBehavior(),
        // A temporary Navigator would consume/reset the browser's initial deep
        // link before the authenticated application can handle it.
        builder: (context, _) => Scaffold(
          body: snapshot.hasError
              ? const ErrorView(
                  message: 'Startup failed. Check the selected environment configuration and authentication service.',
                )
              : const LoadingView(),
        ),
      );
    },
  );
}
