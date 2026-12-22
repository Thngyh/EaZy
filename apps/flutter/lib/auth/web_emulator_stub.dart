import 'package:firebase_core/firebase_core.dart';

Future<void> prepare(FirebaseOptions options, String host) =>
    Future.error(StateError('Web emulator bootstrap is Web-only.'));

void verify() => throw StateError('Web emulator bootstrap is Web-only.');

double warningInset() => 0;
