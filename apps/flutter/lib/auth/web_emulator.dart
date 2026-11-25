import 'dart:convert';
import 'dart:js_interop';

import 'package:firebase_core/firebase_core.dart';

@JS('eazyPrepareLocalAuth')
external JSPromise<JSAny?> _prepare(JSString configuration);

@JS('eazyVerifyLocalAuth')
external JSBoolean _verify();

@JS('eazyLocalAuthWarningInset')
external JSNumber _warningInset();

double warningInset() => _warningInset().toDartDouble;

Future<void> prepare(FirebaseOptions options, String host) async {
  await _prepare(
    jsonEncode({
      'host': host,
      'options': {
        'apiKey': options.apiKey,
        'appId': options.appId,
        'messagingSenderId': options.messagingSenderId,
        'projectId': options.projectId,
        'databaseURL': options.databaseURL,
      },
    }).toJS,
  ).toDart;
}

void verify() {
  if (!_verify().toDart) {
    throw StateError('Local Auth emulator binding was not confirmed.');
  }
}
