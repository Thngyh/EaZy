// Explicit synthetic-only rendered UI harness. Never used by lib/main.dart.
// No Firebase initialization, real credentials, real data or network API calls.
import 'dart:async';
import 'dart:convert';

import 'package:eazy/auth/identity_boundary.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/theme.dart';
import 'package:eazy/product/capabilities.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

class BrowserFixtureIdentity implements IdentityGateway {
  BrowserFixtureIdentity({required this.signedIn});
  bool signedIn;
  final controller = StreamController<AppIdentity?>.broadcast();
  @override
  Stream<AppIdentity?> get changes async* {
    yield signedIn ? const AppIdentity('synthetic-browser-person') : null;
    yield* controller.stream;
  }

  @override
  Future<String?> idToken() async => 'synthetic-browser-test-token';
  @override
  Future<void> signIn(String email, String password) async =>
      throw Exception('Synthetic browser fixture cannot authenticate.');
  @override
  Future<void> signOut() async {
    signedIn = false;
    controller.add(null);
  }
}

void main() {
  final role = Uri.base.queryParameters['role'] == 'TENANT'
      ? 'TENANT'
      : 'OWNER';
  final screen = Uri.base.queryParameters['screen'] ?? 'overview';
  final identity = BrowserFixtureIdentity(signedIn: screen != 'signin');
  final api = ApiClient(
    StagingEnvironment({
      'EAZY_ENV': 'staging',
      'FIREBASE_PROJECT_ID': 'eazy-staging-contract',
      'EAZY_STAGING_PROJECT_ID': 'eazy-staging-contract',
      'EAZY_API_BASE_URL': 'https://api.example.test/api/v1',
      'FIREBASE_API_KEY': 'AIza${List.filled(35, 'a').join()}',
      'FIREBASE_APP_ID': '1:123456789012:web:0123456789abcdef',
      'FIREBASE_MESSAGING_SENDER_ID': '123456789012',
      'FIREBASE_AUTH_DOMAIN': 'eazy-staging-contract.firebaseapp.com',
    }),
    identity,
    client: MockClient((request) async {
      final path = request.url.path;
      Object result = {'items': <Object?>[], 'next_cursor': null};
      if (path.endsWith('/health')) {
        result = {
          'status': 'ok',
          'environment': 'staging',
          'firebase_mode': 'cloud',
          'project_id': 'eazy-staging-contract',
        };
      }
      if (path.endsWith('/me')) {
        result = {'uid': 'synthetic-browser-person', 'role': role};
      }
      if (path.endsWith('/properties')) {
        result = {
          'items': [
            {
              'id': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
              'name': 'Synthetic test property',
              'address': 'Browser fixture · no real tenancy',
              'description': '',
              'version': 1,
            },
          ],
          'next_cursor': null,
        };
      }
      return http.Response(
        jsonEncode(result),
        200,
        headers: {'content-type': 'application/json'},
      );
    }),
  );
  final page =
      ProductPage.values.where((p) => p.name == screen).firstOrNull ??
      ProductPage.overview;
  runApp(
    MaterialApp(
      theme: eazyTheme(),
      title: 'EaZy · synthetic UI test',
      home: Scaffold(
        body: Column(
          children: [
            const Material(
              color: EaZyColors.goldSoft,
              child: SafeArea(
                bottom: false,
                child: Padding(
                  padding: EdgeInsets.all(8),
                  child: Center(
                    child: Text(
                      'Synthetic UI test · no cloud access or real readings',
                      style: TextStyle(fontSize: 13),
                    ),
                  ),
                ),
              ),
            ),
            Expanded(
              child: IdentityBoundary(
                identity: identity,
                api: api,
                initialPage: page,
              ),
            ),
          ],
        ),
      ),
    ),
  );
}
