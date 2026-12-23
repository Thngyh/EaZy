import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';

import '../auth/firebase_identity_gateway.dart';
import '../auth/identity_gateway.dart';
import '../core/api_client.dart';

bool supportsSparkPush(ApiClient api) =>
    api.environment.sparkLocal &&
    !kIsWeb &&
    defaultTargetPlatform == TargetPlatform.android;

Future<void> _register(ApiClient api, String token, bool enabled) async {
  await api.request(
    'PATCH',
    'notifications/push-device',
    body: {'token': token, 'enabled': enabled},
  );
}

Future<void> setPushPreference(ApiClient api, bool enabled) async {
  if (!api.environment.sparkLocal) {
    await api.request(
      'PATCH',
      'notifications/push-preference',
      body: {'enabled': enabled},
    );
    return;
  }
  if (!supportsSparkPush(api)) {
    throw const ApiFailure('Enable background push from the Android app.');
  }
  final messaging = FirebaseMessaging.instance;
  if (enabled) {
    final permission = await messaging.requestPermission();
    if (permission.authorizationStatus != AuthorizationStatus.authorized &&
        permission.authorizationStatus != AuthorizationStatus.provisional) {
      throw const ApiFailure('Allow notifications in Android settings first.');
    }
    final token = await messaging.getToken();
    if (token == null || token.isEmpty) {
      throw const ApiFailure('The Firebase push registration is unavailable.');
    }
    await _register(api, token, true);
    await api.request(
      'PATCH',
      'notifications/push-preference',
      body: {'enabled': true},
    );
    await messaging.setAutoInitEnabled(true);
  } else {
    await api.request(
      'PATCH',
      'notifications/push-preference',
      body: {'enabled': false},
    );
    await _unregister(api);
  }
}

Future<void> _unregister(ApiClient api) async {
  final messaging = FirebaseMessaging.instance;
  try {
    final token = await messaging.getToken();
    if (token != null && token.isNotEmpty) await _register(api, token, false);
  } catch (_) {
    // Delete the installation token even if the staging API is unavailable.
  }
  await messaging.setAutoInitEnabled(false);
  await messaging.deleteToken();
}

Future<void> _sync(ApiClient api, {String? token}) async {
  final user = FirebaseAuth.instance.currentUser;
  if (user == null || !user.emailVerified) return;
  try {
    final preference = await api.request(
      'GET',
      'notifications/push-preference',
    );
    if (FirebaseAuth.instance.currentUser?.uid != user.uid ||
        preference['enabled'] != true) {
      return;
    }
    final messaging = FirebaseMessaging.instance;
    final permission = await messaging.getNotificationSettings();
    if (permission.authorizationStatus != AuthorizationStatus.authorized &&
        permission.authorizationStatus != AuthorizationStatus.provisional) {
      return;
    }
    final current = token ?? await messaging.getToken();
    if (current != null &&
        current.isNotEmpty &&
        FirebaseAuth.instance.currentUser?.uid == user.uid) {
      await _register(api, current, true);
      await messaging.setAutoInitEnabled(true);
    }
  } catch (_) {
    // A later active session or the explicit preference control can retry.
  }
}

void configureSparkPush(ApiClient api, IdentityGateway identity) {
  if (!supportsSparkPush(api)) return;
  if (identity is FirebaseIdentityGateway) {
    identity.beforeSignOut = () => _unregister(api);
  }
  FirebaseAuth.instance.authStateChanges().listen((_) => unawaited(_sync(api)));
  FirebaseMessaging.instance.onTokenRefresh.listen((token) {
    unawaited(_sync(api, token: token));
  });
}
