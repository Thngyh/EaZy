import 'package:flutter/material.dart';

import 'preview/app.dart';

/// Independent static entrypoint. Never imports/calls the normal Firebase bootstrap.
void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const PreviewApp());
}
