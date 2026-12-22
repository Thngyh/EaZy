import '../core/api_client.dart';
import 'account_gateway.dart';

const accountLegalDraftVersion = 'draft-2026-11-24';

class AccountState {
  const AccountState({
    required this.uid,
    required this.emailVerified,
    required this.state,
    required this.available,
    this.email,
    this.role,
    this.reservedRole,
    this.username,
    this.phone,
    this.gender,
    this.birthDate,
    this.avatar,
    this.revision = 0,
    this.legacyApproved = false,
    this.intentConfirmed = false,
  });
  factory AccountState.fromJson(Map<String, Object?> value) {
    final uid = value['uid'];
    final role = value['role'];
    final reserved = value['reserved_role'];
    if (uid is! String ||
        (role != null && !{'OWNER', 'TENANT'}.contains(role)) ||
        (reserved != null && !{'OWNER', 'TENANT'}.contains(reserved)) ||
        value['email_verified'] is! bool ||
        value['onboarding_state'] is! String ||
        value['onboarding_available'] is! bool ||
        (value['username'] != null && value['username'] is! String) ||
        (value['phone'] != null && value['phone'] is! String) ||
        (value['email'] != null && value['email'] is! String) ||
        value['revision'] is! int ||
        (value['legacy_onboarding_approved'] != null &&
            value['legacy_onboarding_approved'] is! bool) ||
        (value['registration_intent_confirmed'] != null &&
            value['registration_intent_confirmed'] is! bool) ||
        (value['revision'] as int) < 0) {
      throw const ApiFailure('Unexpected account response.');
    }
    return AccountState(
      uid: uid,
      email: value['email'] as String?,
      emailVerified: value['email_verified'] as bool,
      role: role as String?,
      reservedRole: reserved as String?,
      username: value['username'] as String?,
      phone: value['phone'] as String?,
      gender: value['gender'] as String?,
      birthDate: value['birth_date'] as String?,
      avatar: value['avatar'] as String?,
      revision: value['revision'] as int,
      state: value['onboarding_state'] as String,
      available: value['onboarding_available'] as bool,
      legacyApproved: value['legacy_onboarding_approved'] == true,
      intentConfirmed: value['registration_intent_confirmed'] == true,
    );
  }
  final String uid;
  final String? email;
  final bool emailVerified;
  final String? role;
  final String? reservedRole;
  final String? username;
  final String? phone;
  final String? gender, birthDate, avatar;
  final int revision;
  final String state;
  final bool available;
  final bool legacyApproved;
  final bool intentConfirmed;
}

class AccountApi {
  const AccountApi(this.api);
  final ApiClient api;

  Future<AccountState> status() async =>
      AccountState.fromJson(await api.request('GET', 'account'));

  Future<AccountState> saveDraft(RegistrationDraft draft) async =>
      AccountState.fromJson(
        await api.request(
          'POST',
          'account/registration-draft',
          body: {
            'username': draft.username,
            'phone': draft.phone,
            'role': draft.role,
            'acknowledged': true,
            'legal_version': accountLegalDraftVersion,
          },
        ),
      );

  Future<AccountState> onboard({
    required String username,
    required String role,
    required bool acknowledged,
    String? phone,
  }) async => AccountState.fromJson(
    await api.request(
      'POST',
      'account/onboarding',
      body: {
        'username': username,
        'phone': phone,
        'role': role,
        'acknowledged': acknowledged,
        'legal_version': accountLegalDraftVersion,
      },
    ),
  );

  Future<AccountState> saveProfile({
    required String username,
    required int revision,
    String? phone,
    String? gender,
    String? birthDate,
    String? avatar,
  }) async => AccountState.fromJson(
    await api.request(
      'PATCH',
      'account/profile',
      body: {
        'username': username,
        'phone': phone,
        'revision': revision,
        'gender': gender,
        'birth_date': birthDate,
        'avatar': avatar,
      },
    ),
  );
}

String accountRequestError(Object error) {
  if (error is ApiFailure) {
    return switch (error.code) {
      'EMAIL_NOT_VERIFIED' =>
        'Verify your email, then check your account again.',
      'ROLE_LOCKED' || 'ROLE_CONFLICT' || 'ROLE_REMOVED' =>
        'This account role cannot be changed here. Contact support.',
      'EXISTING_ACCOUNT_REVIEW' => 'This existing account needs operator approval before first-time onboarding.',
      'REGISTRATION_INTENT_REQUIRED' => 'The original pre-verification choice could not be confirmed. Contact support.',
      'ONBOARDING_PENDING' => 'Your request may already be processing. Check account status before retrying.',
      'PROFILE_CONFLICT' =>
        'Your profile changed. Reload it before saving again.',
      'ONBOARDING_UNAVAILABLE' => 'Account setup is not available yet. Your account has been kept; try again later.',
      _ => error.message,
    };
  }
  return 'Account service is unavailable. Try again later.';
}
