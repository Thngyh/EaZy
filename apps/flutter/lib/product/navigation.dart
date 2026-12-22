import 'package:flutter/material.dart';

import 'capabilities.dart';

/// Connect the shared fixed header to the current authenticated shell, without
/// replacing the identity/session subtree when Home is pressed.
class AppNavigationController {
  VoidCallback? home;
  VoidCallback? notifications;
  final destinations = ValueNotifier<List<ProductPage>>([]);
  ValueChanged<ProductPage>? navigate;
  bool owner = false;
}

class AppNavigationScope extends InheritedWidget {
  const AppNavigationScope({
    required this.controller,
    required super.child,
    super.key,
  });
  final AppNavigationController controller;
  static AppNavigationController? maybeOf(BuildContext context) => context
      .dependOnInheritedWidgetOfExactType<AppNavigationScope>()
      ?.controller;
  @override
  bool updateShouldNotify(AppNavigationScope oldWidget) =>
      controller != oldWidget.controller;
}
