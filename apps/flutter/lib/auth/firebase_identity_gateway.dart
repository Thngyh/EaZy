import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/foundation.dart';

import 'identity_gateway.dart';
import 'account_gateway.dart';

class FirebaseIdentityGateway
    implements IdentityGateway, RecentIdentityGateway, AccountIdentityGateway {
  FirebaseIdentityGateway(this.auth, {DateTime Function()? now})
    : _now = now ?? DateTime.now;
  final FirebaseAuth auth;
  Future<void> Function()? beforeSignOut;
  final DateTime Function() _now;
  final _mailSent = <String, DateTime>{};
  final _mailPending = <String>{};
  RegistrationDraft? _registrationDraft;
  String? _registrationUid;
  Completer<void>? _registrationSettled;
  bool _registering = false;

  // UX cooldown only. Firebase quotas and public abuse controls remain separate.
  Future<void> _emailAction(String key, Future<void> Function() send) async {
    final sent = _mailSent[key];
    if (_mailPending.contains(key) ||
        (sent != null &&
            _now().difference(sent) < const Duration(minutes: 1))) {
      throw const AccountFailure(
        'email-cooldown',
        'Wait a minute before requesting another email. Check your inbox and spam folder.',
      );
    }
    _mailPending.add(key);
    try {
      await send();
      if (_mailSent.length >= 32) _mailSent.remove(_mailSent.keys.first);
      _mailSent[key] = _now();
    } finally {
      _mailPending.remove(key);
    }
  }

  @override
  RegistrationDraft? get registrationDraft =>
      auth.currentUser?.uid == _registrationUid ? _registrationDraft : null;

  @override
  Future<RegistrationDraft?> draftFor(String uid) async {
    await _registrationSettled?.future;
    return uid == _registrationUid ? registrationDraft : null;
  }

  @override
  bool get passwordAccount => requiresPassword;

  @override
  void clearRegistrationDraft() {
    _registrationDraft = null;
    _registrationUid = null;
  }

  AccountFailure _failure(FirebaseAuthException error) => switch (error.code) {
    'email-already-in-use' => const AccountFailure(
      'duplicate-email',
      'This email may already have an account. Sign in or reset your password.',
    ),
    'weak-password' => const AccountFailure(
      'weak-password',
      'Choose a stronger password.',
    ),
    'invalid-email' => const AccountFailure(
      'invalid-email',
      'Enter a valid email address.',
    ),
    'network-request-failed' => const AccountFailure(
      'network',
      'Cannot reach authentication. Check your connection and authentication service. If registration was interrupted, try signing in first.',
    ),
    'invalid-api-key' ||
    'app-not-authorized' ||
    'configuration-not-found' => const AccountFailure(
      'auth-configuration',
      'Authentication is not configured correctly. Check the selected environment and authentication service.',
    ),
    'too-many-requests' => const AccountFailure(
      'rate-limited',
      'Too many attempts. Try again later.',
    ),
    'requires-recent-login' => const AccountFailure(
      'reauthentication',
      'Sign in again before continuing.',
    ),
    'operation-not-allowed' => const AccountFailure(
      'provider-disabled',
      'This sign-in method is not enabled.',
    ),
    'invalid-credential' ||
    'invalid-login-credentials' ||
    'wrong-password' ||
    'user-not-found' ||
    'user-disabled' ||
    'user-token-expired' ||
    'invalid-user-token' => const AccountFailure(
      'invalid-credentials',
      'The credentials are invalid or expired. Try again or reset your password.',
    ),
    _ => const AccountFailure(
      'unavailable',
      'Authentication service is unavailable. Check your connection and selected environment, then try again.',
    ),
  };

  Future<void> _accountOperation(Future<void> Function() operation) async {
    try {
      await operation();
    } on FirebaseAuthException catch (error) {
      throw _failure(error);
    } on AccountFailure {
      rethrow;
    } on Exception {
      throw const AccountFailure(
        'unavailable',
        'Account service is unavailable. Try again later.',
      );
    }
  }

  @override
  Future<void> register(
    String email,
    String password,
    RegistrationDraft draft,
  ) async {
    if (_registering) {
      throw const AccountFailure(
        'registration-in-progress',
        'Registration is already processing.',
      );
    }
    if (auth.currentUser != null) {
      throw const AccountFailure(
        'already-signed-in',
        'Sign out before creating another account.',
      );
    }
    final problem = passwordProblem(password);
    if (problem != null ||
        emailProblem(email) != null ||
        usernameProblem(draft.username) != null ||
        phoneProblem(draft.phone) != null ||
        !{'OWNER', 'TENANT'}.contains(draft.role)) {
      throw const AccountFailure(
        'invalid-registration',
        'Check your registration fields.',
      );
    }
    _registering = true;
    _registrationSettled = Completer<void>();
    _registrationUid = null;
    _registrationDraft = draft;
    try {
      await _accountOperation(() async {
        final result = await auth.createUserWithEmailAndPassword(
          email: email.trim(),
          password: password,
        );
        _registrationUid = result.user!.uid;
        // AccountSession persists and confirms the immutable backend intent
        // before requesting the first verification email. Never send it here.
      });
    } finally {
      _registering = false;
      _registrationSettled!.complete();
      if (_registrationUid == null) clearRegistrationDraft();
    }
  }

  @override
  Future<void> sendVerification() => _accountOperation(() async {
    final user = auth.currentUser;
    if (user == null) {
      throw const AccountFailure('signed-out', 'Sign in again.');
    }
    await user.reload();
    final current = auth.currentUser;
    if (current == null) {
      throw const AccountFailure('signed-out', 'Sign in again.');
    }
    if (!current.emailVerified) {
      await _emailAction(
        'verify:${current.uid}',
        () => current.sendEmailVerification(),
      );
    }
  });

  @override
  Future<void> reloadAccount() => _accountOperation(() async {
    final user = auth.currentUser;
    if (user == null) {
      throw const AccountFailure('signed-out', 'Sign in again.');
    }
    await user.reload();
    await auth.currentUser?.getIdToken(true);
  });

  @override
  Future<void> sendPasswordReset(String email) => _accountOperation(() async {
    await _emailAction('reset:${email.trim().toLowerCase()}', () async {
      try {
        await auth.sendPasswordResetEmail(email: email.trim());
      } on FirebaseAuthException catch (error) {
        // Keep the same confirmation/cooldown for absent accounts.
        if (error.code != 'user-not-found') rethrow;
      }
    });
  });

  @override
  Future<void> changePassword(
    String currentPassword,
    String newPassword,
  ) async {
    if (passwordProblem(newPassword) case final String problem) {
      throw AccountFailure('weak-password', problem);
    }
    if (!requiresPassword) {
      throw const AccountFailure(
        'external-provider',
        'Manage your password with your sign-in provider.',
      );
    }
    await _accountOperation(() async {
      await reauthenticate(password: currentPassword);
      await auth.currentUser!.updatePassword(newPassword);
      await auth.currentUser!.getIdToken(true);
    });
  }

  @override
  Stream<AppIdentity?> get changes => auth.authStateChanges().map(
    (user) => user == null ? null : AppIdentity(user.uid),
  );

  @override
  Future<String?> idToken() async => auth.currentUser?.getIdToken();

  @override
  Future<void> signIn(String email, String password) async {
    await _accountOperation(() async {
      await auth.signInWithEmailAndPassword(
        email: email.trim(),
        password: password,
      );
    });
  }

  @override
  bool get requiresPassword =>
      auth.currentUser?.providerData.any((p) => p.providerId == 'password') ??
      false;

  @override
  Future<void> reauthenticate({String? password}) async {
    final user = auth.currentUser;
    if (user == null) {
      throw FirebaseAuthException(code: 'user-not-found');
    }
    if (requiresPassword) {
      await user.reauthenticateWithCredential(
        EmailAuthProvider.credential(
          email: user.email!,
          password: password ?? '',
        ),
      );
    } else {
      if (user.providerData.isEmpty) {
        throw FirebaseAuthException(code: 'unsupported-provider');
      }
      final providerId = user.providerData.first.providerId;
      final AuthProvider provider = switch (providerId) {
        'google.com' => GoogleAuthProvider(),
        'github.com' => GithubAuthProvider(),
        'apple.com' || 'microsoft.com' => OAuthProvider(providerId),
        _ => throw FirebaseAuthException(code: 'unsupported-provider'),
      };
      if (kIsWeb) {
        await user.reauthenticateWithPopup(provider);
      } else {
        await user.reauthenticateWithProvider(provider);
      }
    }
    await user.getIdToken(true);
  }

  @override
  Future<void> signOut() async {
    try {
      await beforeSignOut?.call();
    } catch (_) {
      // An unavailable notification transport must not prevent sign-out.
    }
    await _accountOperation(auth.signOut);
    clearRegistrationDraft();
  }
}
