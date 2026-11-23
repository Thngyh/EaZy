import '../core/api_client.dart';

/// The existing client owns transport, tokens, health/project checks and hard denials.
/// This wrapper only discards presentation state following a protected-scope denial.
class ScopeGuardApi extends ApiClient {
  ScopeGuardApi(this.delegate, this.onDenied)
    : super(delegate.environment, delegate.identity);
  final ApiClient delegate;
  final void Function(ApiFailure) onDenied;
  bool invalidated = false;

  @override
  Future<Map<String, Object?>> request(
    String method,
    String path, {
    Map<String, Object?>? body,
    Map<String, String>? query,
    bool authenticated = true,
  }) async {
    if (invalidated && authenticated) {
      throw const ApiFailure(
        'Access changed. Verify your account again.',
        status: 403,
      );
    }
    try {
      final result = await delegate.request(
        method,
        path,
        body: body,
        query: query,
        authenticated: authenticated,
      );
      if (invalidated && authenticated) {
        throw const ApiFailure(
          'Access changed. Previous data was discarded.',
          status: 403,
        );
      }
      return result;
    } on ApiFailure catch (error) {
      if (authenticated &&
          {401, 403, 404}.contains(error.status) &&
          error.code != 'SIMULATION_DISABLED' &&
          !invalidated) {
        invalidated = true;
        onDenied(error);
      }
      rethrow;
    }
  }
}
