import 'dart:convert';

import 'package:http/http.dart' as http;

import '../auth/identity_gateway.dart';
import 'environment.dart';
import 'spark_http_client.dart'
    if (dart.library.io) 'spark_http_client_io.dart';

class ApiFailure implements Exception {
  const ApiFailure(this.message, {this.status = 0, this.code});
  final String message;
  final int status;
  final String? code;
}

class IdentityProfile {
  const IdentityProfile(this.uid, this.role);
  final String uid;
  final String role;
}

class ApiClient {
  ApiClient(this.environment, this.identity, {http.Client? client})
    : _client = client ?? createApiHttpClient(environment);

  final AppEnvironment environment;
  final IdentityGateway identity;
  final http.Client _client;

  Future<Map<String, Object?>> request(
    String method,
    String path, {
    Map<String, Object?>? body,
    Map<String, String>? query,
    bool authenticated = true,
  }) async {
    try {
      return await _requestOnce(
        method,
        path,
        body: body,
        query: query,
        authenticated: authenticated,
      );
    } on ApiFailure catch (error) {
      if (!environment.sparkLocal ||
          method != 'GET' ||
          !{0, 502, 503, 504}.contains(error.status)) {
        rethrow;
      }
      // Only read-only Spark requests can be replayed automatically. Each
      // attempt rechecks the pinned API and obtains the current ID token.
      await Future<void>.delayed(const Duration(milliseconds: 250));
      return _requestOnce(
        method,
        path,
        body: body,
        query: query,
        authenticated: authenticated,
      );
    }
  }

  Future<Map<String, Object?>> _requestOnce(
    String method,
    String path, {
    Map<String, Object?>? body,
    Map<String, String>? query,
    required bool authenticated,
  }) async {
    if (environment.isStaging && authenticated) {
      if (!environment.simulationEnabled &&
          RegExp(r'^(wallets|financial|admin/topup-requests)(/|$)')
              .hasMatch(path)) {
        throw const ApiFailure(
          'Finance is unavailable in Staging.',
          status: 403,
          code: 'SIMULATION_DISABLED',
        );
      }
      // Verify the API destination before releasing an ID token on every request.
      await health();
    }
    final uri = Uri.parse('${environment.apiBase}/$path')
        .replace(queryParameters: query);
    final request = http.Request(method, uri)..followRedirects = false;
    if (authenticated) {
      final token = await identity.idToken();
      if (token == null) {
        throw ApiFailure(
          environment.isStaging
              ? 'Sign in to a Staging account.'
              : 'Sign in to a local test account.',
          status: 401,
        );
      }
      request.headers['Authorization'] = 'Bearer $token';
    }
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    final timeout = Duration(seconds: environment.sparkLocal ? 30 : 10);
    try {
      final response = await http.Response.fromStream(
        await _client.send(request).timeout(timeout),
      ).timeout(timeout);
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 && response.statusCode != 201) {
        final detail = decoded is Map ? decoded['error'] : null;
        final code = detail is Map ? detail['code'] : null;
        final message = switch (response.statusCode) {
          401 => 'Sign in again. Identity could not be verified.',
          403 || 404 => 'Access denied or resource no longer available.',
          409 => 'This record changed. Refresh before trying again.',
          422 => 'Check the fields, invitation or related resources.',
          429 => 'Too many join attempts. Try again later.',
          _ =>
            environment.isStaging
                ? 'Staging service unavailable.'
                : 'Local service unavailable. Check development services.',
        };
        throw ApiFailure(
          message,
          status: response.statusCode,
          code: code is String ? code : null,
        );
      }
      if (decoded is! Map<String, dynamic>) {
        throw const ApiFailure('Unexpected service response.');
      }
      return decoded;
    } on ApiFailure {
      rethrow;
    } on Exception {
      throw ApiFailure(
        environment.isStaging
            ? 'Cannot reach the Staging API.'
            : 'Cannot reach the local API. Check development services.',
      );
    }
  }

  Future<RecordPage> page(String path, {String? cursor}) async {
    final value = await request(
      'GET',
      path,
      query: {'limit': '50', 'cursor': ?cursor},
    );
    final items = value['items'];
    final next = value['next_cursor'];
    if (items is! List || (next != null && next is! String)) {
      throw const ApiFailure('Unexpected page response.');
    }
    return RecordPage(
      items.map((item) => Map<String, Object?>.from(item as Map)).toList(),
      next as String?,
    );
  }

  Future<List<Map<String, Object?>>> records(String path) async {
    final result = <Map<String, Object?>>[];
    final visited = <String>{};
    String? cursor;
    do {
      final value = await page(path, cursor: cursor);
      result.addAll(value.items);
      cursor = value.nextCursor;
      if (cursor != null && (!visited.add(cursor) || visited.length > 100)) {
        throw const ApiFailure(
          'Too many records. Narrow the workspace before continuing.',
        );
      }
    } while (cursor != null);
    return result;
  }

  Future<String> health() async {
    final value = await request('GET', 'health', authenticated: false);
    final staging = environment.isStaging;
    final profileMatches = staging
        ? value['environment'] == 'staging'
        : value['environment'] == null ||
              {'development', 'test'}.contains(value['environment']);
    if (value['status'] != 'ok' ||
        value['firebase_mode'] != (staging ? 'cloud' : 'emulators') ||
        value['project_id'] != environment.projectId ||
        !profileMatches) {
      throw const ApiFailure('API environment or project does not match.');
    }
    return staging
        ? 'API responding · Staging cloud mode (liveness only)'
        : 'API responding · emulator mode (liveness only)';
  }

  Future<IdentityProfile> me() async {
    final value = await request('GET', 'me');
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

class RecordPage {
  const RecordPage(this.items, this.nextCursor);
  final List<Map<String, Object?>> items;
  final String? nextCursor;
}
