import 'dart:async';

import '../auth/identity_gateway.dart';
import '../core/api_client.dart';

enum PreviewPersona { owner, tenant }

/// Persona selection is presentation state, never authentication or privileges.
final class PreviewIdentityGateway implements IdentityGateway {
  final _changes = StreamController<AppIdentity?>.broadcast(sync: true);
  PreviewPersona? _persona;
  PreviewPersona? get persona => _persona;
  String? get uid => switch (_persona) {
    PreviewPersona.owner => 'preview-owner',
    PreviewPersona.tenant => 'preview-tenant',
    null => null,
  };
  String? get role => switch (_persona) {
    PreviewPersona.owner => 'OWNER',
    PreviewPersona.tenant => 'TENANT',
    null => null,
  };

  void select(PreviewPersona persona) {
    _persona = persona;
    _changes.add(AppIdentity(uid!));
  }

  @override
  Stream<AppIdentity?> get changes => _changes.stream;
  @override
  Future<String?> idToken() async => null;
  @override
  Future<void> signIn(String email, String password) async =>
      throw const ApiFailure(
        'No credentials or sign-in exist in Preview.',
        status: 403,
        code: 'SIMULATION_DISABLED',
      );
  @override
  Future<void> signOut() async {
    _persona = null;
    _changes.add(null);
  }

  Future<void> dispose() => _changes.close();
}
