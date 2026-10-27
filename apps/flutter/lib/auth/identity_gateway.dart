class AppIdentity {
  const AppIdentity(this.uid);
  final String uid;
}

abstract interface class IdentityGateway {
  Stream<AppIdentity?> get changes;
  Future<String?> idToken();
  Future<void> signIn(String email, String password);
  Future<void> signOut();
}

abstract interface class RecentIdentityGateway {
  bool get requiresPassword;
  Future<void> reauthenticate({String? password});
}
