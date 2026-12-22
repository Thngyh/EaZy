import 'package:flutter/material.dart';

/// Preserve scrollbars, wheel/touch/keyboard scrolling, and refresh notifications.
class EaZyScrollBehavior extends MaterialScrollBehavior {
  const EaZyScrollBehavior();
  @override
  ScrollPhysics getScrollPhysics(BuildContext context) =>
      const ClampingScrollPhysics();
  @override
  Widget buildOverscrollIndicator(
    BuildContext context,
    Widget child,
    ScrollableDetails details,
  ) => child;
}
