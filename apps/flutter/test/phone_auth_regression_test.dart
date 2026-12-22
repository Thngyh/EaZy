import 'package:eazy/auth/account_gateway.dart';
import 'package:eazy/auth/firebase_identity_gateway.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter_test/flutter_test.dart';

import 'firebase_account_gateway_test.dart' show ProviderAuth, ProviderUser;

class CapturingAuth extends ProviderAuth {
  String? createdPassword;
  String? loginPassword;

  @override
  Future<UserCredential> createUserWithEmailAndPassword({
    required String email,
    required String password,
  }) {
    createdPassword = password;
    return super.createUserWithEmailAndPassword(
      email: email,
      password: password,
    );
  }

  @override
  Future<UserCredential> signInWithEmailAndPassword({
    required String email,
    required String password,
  }) {
    loginPassword = password;
    return super.signInWithEmailAndPassword(email: email, password: password);
  }
}

void main() {
  for (final password in ['A2345678', 'A23456789012']) {
    for (final role in ['OWNER', 'TENANT']) {
      test(
        'registration accepts ${password.length} characters for $role',
        () async {
          final auth = CapturingAuth();
          final gateway = FirebaseIdentityGateway(auth);
          await gateway.register(
            'phone@eazy.test',
            password,
            RegistrationDraft(username: 'Phone Tester', role: role),
          );
          expect(auth.creates, 1);
          expect(auth.createdPassword, password);
          expect(gateway.registrationDraft!.role, role);
          expect(auth.account!.emailRequests, 0);
        },
      );
    }

    test(
      'password update accepts ${password.length} characters after reauthentication',
      () async {
        final auth = ProviderAuth()..account = ProviderUser(<String>[]);
        final gateway = FirebaseIdentityGateway(auth);
        await gateway.changePassword('Existing-long-password-123', password);
        expect(auth.account!.events, [
          'reauthenticate',
          'refresh-token',
          'update-password',
          'refresh-token',
        ]);
      },
    );
  }

  for (final password in ['A234567', 'A234567890123', 'abcdefgh', '12345678']) {
    test(
      'invalid new password is rejected before any provider action: ${password.length}',
      () async {
        final auth = ProviderAuth();
        final gateway = FirebaseIdentityGateway(auth);
        expect(passwordProblem(password), isNotNull);
        await expectLater(
          gateway.register(
            'phone@eazy.test',
            password,
            const RegistrationDraft(username: 'Phone Tester', role: 'OWNER'),
          ),
          throwsA(isA<AccountFailure>()),
        );
        expect(auth.creates, 0);
        auth.account = ProviderUser(<String>[]);
        await expectLater(
          gateway.changePassword('Existing-long-password-123', password),
          throwsA(isA<AccountFailure>()),
        );
        expect(auth.account!.events, isEmpty);
      },
    );
  }

  test('legacy long passwords still reach the login SDK unchanged', () async {
    final auth = CapturingAuth();
    final gateway = FirebaseIdentityGateway(auth);
    const legacy = 'Previously-valid-password-123';
    await gateway.signIn('phone@eazy.test', legacy);
    expect(auth.signIns, 1);
    expect(auth.loginPassword, legacy);
    expect(auth.creates, 0);
  });

  for (final entry in {
    'network-request-failed': 'network',
    'invalid-api-key': 'auth-configuration',
    'app-not-authorized': 'auth-configuration',
    'configuration-not-found': 'auth-configuration',
    'internal-error': 'unavailable',
    'unknown': 'unavailable',
  }.entries) {
    test(
      'registration ${entry.key} is not misreported as an expired password',
      () async {
        final auth = ProviderAuth()..createError = entry.key;
        final gateway = FirebaseIdentityGateway(auth);
        await expectLater(
          gateway.register(
            'phone@eazy.test',
            'A2345678',
            const RegistrationDraft(username: 'Phone Tester', role: 'OWNER'),
          ),
          throwsA(
            isA<AccountFailure>()
                .having((e) => e.code, 'safe category', entry.value)
                .having(
                  (e) => e.message.contains('invalid or expired'),
                  'no false password diagnosis',
                  false,
                )
                .having(
                  (e) => e.message.contains('provider messages'),
                  'no raw SDK detail',
                  false,
                ),
          ),
        );
        expect(auth.creates, 1);
        expect(auth.currentUser, isNull);
        expect(gateway.registrationDraft, isNull);
      },
    );
  }

  for (final code in [
    'invalid-credential',
    'invalid-login-credentials',
    'wrong-password',
    'user-not-found',
    'user-disabled',
  ]) {
    test('login $code keeps uniform non-enumerating feedback', () async {
      final auth = ProviderAuth()..signInError = code;
      await expectLater(
        FirebaseIdentityGateway(auth).signIn('phone@eazy.test', 'wrong'),
        throwsA(
          isA<AccountFailure>()
              .having((e) => e.code, 'category', 'invalid-credentials')
              .having(
                (e) => e.message,
                'uniform message',
                'The credentials are invalid or expired. Try again or reset your password.',
              ),
        ),
      );
      expect(auth.signIns, 1);
    });
  }
}
