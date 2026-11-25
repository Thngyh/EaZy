import 'dart:async';

import 'package:eazy/auth/account_gateway.dart';
import 'package:eazy/auth/firebase_bootstrap.dart';
import 'package:eazy/auth/firebase_identity_gateway.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter_test/flutter_test.dart';

class ProviderInfo extends Fake implements UserInfo {
  @override
  String get providerId => 'password';
}

class ProviderUser extends Fake implements User {
  ProviderUser(this.events);
  final List<String> events;
  bool verificationFails = false;
  bool reauthenticationFails = false;
  int emailRequests = 0;
  @override
  String get uid => 'sdk-account';
  @override
  String? get email => 'sdk@eazy.test';
  @override
  bool get emailVerified => false;
  @override
  List<UserInfo> get providerData => [ProviderInfo()];
  @override
  Future<void> reload() async {
    events.add('reload');
  }

  @override
  Future<String?> getIdToken([bool forceRefresh = false]) async {
    events.add(forceRefresh ? 'refresh-token' : 'get-token');
    return 'synthetic-sdk-token';
  }

  @override
  Future<void> sendEmailVerification([ActionCodeSettings? settings]) async {
    emailRequests++;
    if (verificationFails) {
      throw FirebaseAuthException(
        code: 'network-request-failed',
        message: 'private provider detail',
      );
    }
  }

  @override
  Future<UserCredential> reauthenticateWithCredential(
    AuthCredential credential,
  ) async {
    events.add('reauthenticate');
    if (reauthenticationFails) {
      throw FirebaseAuthException(code: 'wrong-password');
    }
    return ProviderCredential(this);
  }

  @override
  Future<void> updatePassword(String password) async {
    events.add('update-password');
  }
}

class ProviderCredential extends Fake implements UserCredential {
  ProviderCredential(this.account);
  final User account;
  @override
  User? get user => account;
}

class ProviderAuth extends Fake implements FirebaseAuth {
  final events = <String>[];
  ProviderUser? account;
  Persistence? persistence;
  int creates = 0, signIns = 0, resets = 0;
  String? createError;
  String? signInError;
  String? resetError;
  bool verificationFails = false;
  Completer<void>? createGate;
  @override
  User? get currentUser => account;
  @override
  Stream<User?> authStateChanges() => Stream.value(account);
  @override
  Future<void> setPersistence(Persistence value) async {
    persistence = value;
  }

  @override
  Future<UserCredential> createUserWithEmailAndPassword({
    required String email,
    required String password,
  }) async {
    creates++;
    if (createGate != null) await createGate!.future;
    if (createError != null) {
      throw FirebaseAuthException(
        code: createError!,
        message: 'do not show provider messages',
      );
    }
    account = ProviderUser(events)..verificationFails = verificationFails;
    return ProviderCredential(account!);
  }

  @override
  Future<UserCredential> signInWithEmailAndPassword({
    required String email,
    required String password,
  }) async {
    signIns++;
    if (signInError != null) {
      throw FirebaseAuthException(
        code: signInError!,
        message: 'do not log raw credentials',
      );
    }
    account = ProviderUser(events);
    return ProviderCredential(account!);
  }

  @override
  Future<void> signOut() async {
    account = null;
  }

  @override
  Future<void> sendPasswordResetEmail({
    required String email,
    ActionCodeSettings? actionCodeSettings,
  }) async {
    resets++;
    if (resetError != null) throw FirebaseAuthException(code: resetError!);
  }
}

const draft = RegistrationDraft(username: 'sdk_profile', role: 'OWNER');
void main() {
  test('each mounted identity boundary receives the current UID on a fresh subscription', () async {
    final auth = ProviderAuth()..account = ProviderUser(<String>[]);
    final gateway = FirebaseIdentityGateway(auth);
    expect((await gateway.changes.first)!.uid, 'sdk-account');
    expect((await gateway.changes.first)!.uid, 'sdk-account');
  });
  test('successful verification resend is bounded without changing the UID or draft', () async {
    var now = DateTime.utc(2026, 11, 25);
    final auth = ProviderAuth();
    final gateway = FirebaseIdentityGateway(auth, now: () => now);
    await gateway.register('sdk@eazy.test', 'Strong-password-123', draft);
    expect(auth.account!.emailRequests, 0);
    await gateway
        .sendVerification(); // Caller has already confirmed the backend intent.
    await expectLater(
      gateway.sendVerification(),
      throwsA(
        isA<AccountFailure>().having((e) => e.code, 'code', 'email-cooldown'),
      ),
    );
    expect(auth.account!.emailRequests, 1);
    expect(gateway.registrationDraft!.role, 'OWNER');
    now = now.add(const Duration(minutes: 1));
    await gateway.sendVerification();
    expect(auth.account!.emailRequests, 2);
    expect(auth.creates, 1);
  });
  test('reset cooldown treats missing accounts identically and failed sends remain retryable', () async {
    var now = DateTime.utc(2026, 11, 25);
    final auth = ProviderAuth()..resetError = 'user-not-found';
    final gateway = FirebaseIdentityGateway(auth, now: () => now);
    await gateway.sendPasswordReset('Unknown@eazy.test');
    await expectLater(
      gateway.sendPasswordReset('unknown@eazy.test'),
      throwsA(
        isA<AccountFailure>().having((e) => e.code, 'code', 'email-cooldown'),
      ),
    );
    expect(auth.resets, 1);
    now = now.add(const Duration(minutes: 1));
    auth.resetError = 'network-request-failed';
    await expectLater(
      gateway.sendPasswordReset('unknown@eazy.test'),
      throwsA(isA<AccountFailure>()),
    );
    auth.resetError = null;
    await gateway.sendPasswordReset('unknown@eazy.test');
    expect(auth.resets, 3);
  });
  test(
    'draft waits for registration result and is bound to the created UID',
    () async {
      final auth = ProviderAuth()..createGate = Completer<void>();
      final gateway = FirebaseIdentityGateway(auth);
      final registering = gateway.register(
        'sdk@eazy.test',
        'Strong-password-123',
        draft,
      );
      var settled = false;
      final recovering = gateway.draftFor('sdk-account').then((value) {
        settled = true;
        return value;
      });
      await Future<void>.delayed(Duration.zero);
      expect(settled, isFalse);
      auth.createGate!.complete();
      await registering;
      expect((await recovering)!.role, 'OWNER');
      expect(await gateway.draftFor('another-uid'), isNull);
      await gateway.signOut();
      expect(await gateway.draftFor('sdk-account'), isNull);
    },
  );
  test(
    'failed duplicate registration cannot lend a stale draft to later login',
    () async {
      final auth = ProviderAuth()..createError = 'email-already-in-use';
      final gateway = FirebaseIdentityGateway(auth);
      await expectLater(
        gateway.register('sdk@eazy.test', 'Strong-password-123', draft),
        throwsA(isA<AccountFailure>()),
      );
      expect(gateway.registrationDraft, isNull);
      await gateway.signIn('sdk@eazy.test', 'Strong-password-123');
      expect(await gateway.draftFor('sdk-account'), isNull);
    },
  );
  test('SDK boundary rejects overlapping registration without a second provider request', () async {
    final auth = ProviderAuth()..createGate = Completer<void>();
    final gateway = FirebaseIdentityGateway(auth);
    final first = gateway.register(
      'sdk@eazy.test',
      'Strong-password-123',
      draft,
    );
    await expectLater(
      gateway.register('other@eazy.test', 'Strong-password-123', draft),
      throwsA(
        isA<AccountFailure>().having(
          (e) => e.code,
          'code',
          'registration-in-progress',
        ),
      ),
    );
    expect(auth.creates, 1);
    auth.createGate!.complete();
    await first;
    expect(auth.creates, 1);
  });
  test('Firebase registration uses one provider account and defers verification until intent', () async {
    final auth = ProviderAuth();
    final gateway = FirebaseIdentityGateway(auth);
    await gateway.register('sdk@eazy.test', 'Strong-password-123', draft);
    expect(auth.creates, 1);
    expect(auth.account!.emailRequests, 0);
    await gateway.sendVerification(); // Separately ordered by AccountSession.
    expect(auth.account!.emailRequests, 1);
    expect(gateway.registrationDraft!.role, 'OWNER');
    await gateway.signOut();
    expect(auth.currentUser, isNull);
    expect(gateway.registrationDraft, isNull);
  });
  test(
    'failed email send after creation keeps the same account for resend',
    () async {
      final auth = ProviderAuth()..verificationFails = true;
      final gateway = FirebaseIdentityGateway(auth);
      await gateway.register('sdk@eazy.test', 'Strong-password-123', draft);
      expect(auth.account!.emailRequests, 0);
      await expectLater(
        gateway.sendVerification(),
        throwsA(isA<AccountFailure>().having((e) => e.code, 'code', 'network')),
      );
      expect(auth.account, isNotNull);
      expect(auth.creates, 1);
      await expectLater(
        gateway.register('sdk@eazy.test', 'Strong-password-123', draft),
        throwsA(
          isA<AccountFailure>().having(
            (e) => e.code,
            'code',
            'already-signed-in',
          ),
        ),
      );
      auth.account!.verificationFails = false;
      await gateway.sendVerification();
      expect(auth.account!.emailRequests, 2);
      expect(auth.creates, 1);
    },
  );
  for (final code in [
    'email-already-in-use',
    'weak-password',
    'network-request-failed',
  ]) {
    test(
      'provider $code has safe registration feedback with no automatic retry',
      () async {
        final auth = ProviderAuth()..createError = code;
        final gateway = FirebaseIdentityGateway(auth);
        await expectLater(
          gateway.register('sdk@eazy.test', 'Strong-password-123', draft),
          throwsA(
            isA<AccountFailure>().having(
              (e) => e.message.contains('provider messages'),
              'no raw message',
              false,
            ),
          ),
        );
        expect(auth.creates, 1);
      },
    );
  }
  test('invalid client fields do not contact provider', () async {
    final auth = ProviderAuth();
    final gateway = FirebaseIdentityGateway(auth);
    await expectLater(
      gateway.register('sdk@eazy.test', 'weak', draft),
      throwsA(isA<AccountFailure>()),
    );
    expect(auth.creates, 0);
  });
  test(
    'invalid login feedback and password reset do not reveal account existence',
    () async {
      final auth = ProviderAuth()..signInError = 'invalid-credential';
      final gateway = FirebaseIdentityGateway(auth);
      await expectLater(
        gateway.signIn('sdk@eazy.test', 'wrong'),
        throwsA(
          isA<AccountFailure>().having(
            (e) => e.code,
            'code',
            'invalid-credentials',
          ),
        ),
      );
      auth.resetError = 'user-not-found';
      await gateway.sendPasswordReset('unknown@eazy.test');
      expect(auth.resets, 1);
      auth.resetError = 'network-request-failed';
      await expectLater(
        gateway.sendPasswordReset('sdk@eazy.test'),
        throwsA(isA<AccountFailure>()),
      );
    },
  );
  test(
    'password update follows successful reauthentication and refresh',
    () async {
      final auth = ProviderAuth()..account = ProviderUser(<String>[]);
      final gateway = FirebaseIdentityGateway(auth);
      await gateway.changePassword('old-password', 'New-password-123');
      expect(auth.account!.events, [
        'reauthenticate',
        'refresh-token',
        'update-password',
        'refresh-token',
      ]);
      auth.account!.events.clear();
      auth.account!.reauthenticationFails = true;
      await expectLater(
        gateway.changePassword('wrong', 'New-password-123'),
        throwsA(isA<AccountFailure>()),
      );
      expect(auth.account!.events, ['reauthenticate']);
    },
  );
  test('Web policy is tab-session persistence; Android keeps native SDK persistence', () async {
    final auth = ProviderAuth();
    await configureWebSession(auth);
    expect(auth.persistence, Persistence.SESSION);
    // bootstrapFirebase's existing platform tests verify that this helper is called
    // only for Web; native Firebase owns persistence and app stores no password.
  });
}
