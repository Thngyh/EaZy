import 'identity_gateway.dart';

class RegistrationDraft {
  const RegistrationDraft({
    required this.username,
    required this.role,
    this.phone,
  });
  final String username;
  final String role;
  final String? phone;
}

class AccountFailure implements Exception {
  const AccountFailure(this.code, this.message);
  final String code;
  final String message;
}

abstract interface class AccountIdentityGateway implements IdentityGateway {
  RegistrationDraft? get registrationDraft;
  Future<RegistrationDraft?> draftFor(String uid);
  bool get passwordAccount;
  Future<void> register(String email, String password, RegistrationDraft draft);
  Future<void> sendVerification();
  Future<void> reloadAccount();
  Future<void> sendPasswordReset(String email);
  Future<void> changePassword(String currentPassword, String newPassword);
  void clearRegistrationDraft();
}

String? passwordProblem(String value) {
  if (value.length < 12 || value.length > 128) {
    return 'Use a password between 12 and 128 characters.';
  }
  if (!RegExp(r'[A-Za-z]').hasMatch(value) ||
      !RegExp(r'[0-9]').hasMatch(value)) {
    return 'Include both a letter and a number.';
  }
  return null;
}

String? usernameProblem(String? value) =>
    value != null &&
        value == value.trim() &&
        RegExp(r"^[A-Za-z0-9][A-Za-z0-9 _.'()/@-]{2,31}$").hasMatch(value)
    ? null
    : "Use 3–32 English letters, numbers, spaces or . _ ' - / ( ) @.";

String? phoneProblem(String? value) =>
    value == null ||
        value.isEmpty ||
        RegExp(r'^\+[1-9][0-9]{7,14}$').hasMatch(value)
    ? null
    : 'Use an international number starting with +, or leave it empty.';

String? emailProblem(String? value) =>
    value != null &&
        value.length <= 254 &&
        RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(value.trim())
    ? null
    : 'Enter a valid email address.';
