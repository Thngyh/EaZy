import 'dart:convert';
import 'package:http/http.dart' as http;
import '../auth/identity_gateway.dart';
import 'environment.dart';

class ApiFailure implements Exception {
  const ApiFailure(this.message);
  final String message;
}

class IdentityProfile {
  const IdentityProfile(this.uid, this.role);
  final String uid;
  final String role;
}

class ApiClient {
  ApiClient(this.environment, this.identity, {http.Client? client})
    : _client = client ?? http.Client();

  final LocalEnvironment environment;
  final IdentityGateway identity;
  final http.Client _client;

  Future<Map<String, Object?>> _get(
    String path, {
    bool authenticated = false,
  }) async {
    final request = http.Request(
      'GET',
      Uri.parse('${environment.apiBase}/$path'),
    )..followRedirects = false;
    if (authenticated) {
      final token = await identity.idToken();
      if (token == null) {
        throw const ApiFailure('Sign in to a local test account.');
      }
      request.headers['Authorization'] = 'Bearer $token';
    }
    try {
      final response = await http.Response.fromStream(
        await _client.send(request).timeout(const Duration(seconds: 10)),
      ).timeout(const Duration(seconds: 10));
      if (response.statusCode != 200) {
        throw const ApiFailure(
          'Request rejected or local service unavailable.',
        );
      }
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const ApiFailure('Unexpected local service response.');
      }
      return decoded;
    } on ApiFailure {
      rethrow;
    } on Exception {
      throw const ApiFailure(
        'Cannot reach the local API. Check development services.',
      );
    }
  }

  Future<String> health() async {
    final value = await _get('health');
    if (value['status'] != 'ok' ||
        value['firebase_mode'] != 'emulators' ||
        value['project_id'] != environment.projectId) {
      throw const ApiFailure('Local API configuration does not match.');
    }
    return 'API responding · emulator mode (liveness only)';
  }

  Future<IdentityProfile> me() async {
    final value = await _get('me', authenticated: true);
    final uid = value['uid'];
    final role = value['role'];
    if (uid is! String ||
        role is! String ||
        !{'OWNER', 'TENANT'}.contains(role)) {
      throw const ApiFailure('Account has no supported role.');
    }
    return IdentityProfile(uid, role);
  }

  void close() => _client.close();
}
