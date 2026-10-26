import 'package:firebase_auth/firebase_auth.dart';

import 'identity_gateway.dart';

class FirebaseIdentityGateway implements IdentityGateway {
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
  Future<void> signOut() => auth.signOut();
}
