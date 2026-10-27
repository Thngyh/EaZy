import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/foundation.dart';

import 'identity_gateway.dart';

class FirebaseIdentityGateway
    implements IdentityGateway, RecentIdentityGateway {
  FirebaseIdentityGateway(this.auth);
  final FirebaseAuth auth;

  @override
  Stream<AppIdentity?> get changes => auth.authStateChanges().map(
    (user) => user == null ? null : AppIdentity(user.uid),
  );

  @override
  Future<String?> idToken() async => auth.currentUser?.getIdToken();

  @override
  Future<void> signIn(String email, String password) async {
    await auth.signInWithEmailAndPassword(email: email, password: password);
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
  Future<void> signOut() => auth.signOut();
}
