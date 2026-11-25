import 'dart:async';
import 'dart:convert';

import 'package:eazy/auth/account_gateway.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

class AccountFixture implements AccountIdentityGateway {
  final updates = StreamController<AppIdentity?>.broadcast(sync: true);
  AppIdentity? current;
  RegistrationDraft? draft;
  String? savedRole = 'TENANT';
  bool legacyApproved = false;
  bool verified = false;
  String? role;
  int signIns = 0,
      registrations = 0,
      signOuts = 0,
      sends = 0,
      reloads = 0,
      resets = 0,
      changesMade = 0;
  AccountFailure? failure;
  Completer<void>? registrationPending;
  @override
  RegistrationDraft? get registrationDraft => draft;
  @override
  Future<RegistrationDraft?> draftFor(String uid) async =>
      current?.uid == uid ? draft : null;
  @override
  bool get passwordAccount => true;
  @override
  Stream<AppIdentity?> get changes async* {
    yield current;
    yield* updates.stream;
  }

  @override
  Future<String?> idToken() async =>
      current == null ? null : 'synthetic-account-token';
  void failIfRequired() {
    if (failure != null) throw failure!;
  }

  @override
  Future<void> signIn(String email, String password) async {
    signIns++;
    failIfRequired();
    current = const AppIdentity('account-person');
    updates.add(current);
  }

  @override
  Future<void> signOut() async {
    signOuts++;
    failIfRequired();
    current = null;
    draft = null;
    updates.add(null);
  }

  @override
  Future<void> register(
    String email,
    String password,
    RegistrationDraft registration,
  ) async {
    registrations++;
    failIfRequired();
    draft = registration;
    if (registrationPending != null) await registrationPending!.future;
    current = const AppIdentity('account-person');
    updates.add(current);
  }

  @override
  Future<void> sendVerification() async {
    sends++;
    failIfRequired();
  }

  @override
  Future<void> reloadAccount() async {
    reloads++;
    failIfRequired();
  }

  @override
  Future<void> sendPasswordReset(String email) async {
    resets++;
    failIfRequired();
  }

  @override
  Future<void> changePassword(
    String currentPassword,
    String newPassword,
  ) async {
    changesMade++;
    failIfRequired();
  }

  @override
  void clearRegistrationDraft() => draft = null;
  Future<void> close() => updates.close();
}

http.Response accountResponse(Object data, [int status = 200]) => http.Response(
  jsonEncode(data),
  status,
  headers: {'content-type': 'application/json'},
);
Map<String, Object?> accountJson(AccountFixture identity) => {
  'uid': 'account-person',
  'email': 'account@eazy.test',
  'email_verified': identity.verified,
  'role': identity.role,
  'reserved_role': identity.savedRole,
  'legacy_onboarding_approved': identity.legacyApproved,
  'username': 'account_person',
  'phone': null,
  'revision': 1,
  'onboarding_state': identity.role != null
      ? 'ready'
      : identity.verified
      ? 'role_required'
      : 'verification_required',
  'onboarding_available': true,
  'registration_intent_confirmed': identity.savedRole != null,
};

MockClient accountBackend(
  AccountFixture identity, {
  List<http.Request>? requests,
}) => MockClient((request) async {
  requests?.add(request);
  final path = request.url.path;
  if (path == '/api/v1/account/registration-draft') {
    final value = jsonDecode(request.body) as Map;
    identity.savedRole = value['role'] as String;
    return accountResponse(accountJson(identity));
  }
  if (path == '/api/v1/account') return accountResponse(accountJson(identity));
  if (path == '/api/v1/me') {
    return accountResponse({'uid': 'account-person', 'role': identity.role});
  }
  if (path == '/api/v1/account/onboarding') {
    final value = jsonDecode(request.body) as Map;
    identity.role = value['role'] as String;
    return accountResponse(accountJson(identity));
  }
  if (path == '/api/v1/account/profile') {
    final value = jsonDecode(request.body) as Map;
    return accountResponse({
      ...accountJson(identity),
      'username': value['username'],
      'phone': value['phone'],
      'revision': 2,
    });
  }
  if (path == '/api/v1/health') {
    return accountResponse({
      'status': 'ok',
      'project_id': 'demo-eazy-local',
      'firebase_mode': 'emulators',
      'environment': 'test',
    });
  }
  return accountResponse({'items': <Object>[], 'next_cursor': null});
});
