import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/states.dart';
import '../management/management.dart';
import '../wallets/wallets.dart';
import 'identity_gateway.dart';

class IdentityBoundary extends StatelessWidget {
  const IdentityBoundary({
    required this.identity,
    required this.api,
    this.testAdmin = false,
    super.key,
  });
  final bool testAdmin;
  final IdentityGateway identity;
  final ApiClient api;

  @override
  Widget build(BuildContext context) => StreamBuilder<AppIdentity?>(
    stream: identity.changes,
    builder: (context, snapshot) {
      if (snapshot.hasError) {
        return const ErrorView(message: 'Authentication state unavailable.');
      }
      if (snapshot.connectionState == ConnectionState.waiting) {
        return const LoadingView();
      }
      final user = snapshot.data;
      if (user == null) {
        return _SignIn(identity: identity, staging: api.environment.isStaging);
      }
      return _VerifiedIdentity(
        key: ValueKey(user.uid),
        identity: identity,
        api: api,
        testAdmin: testAdmin,
      );
    },
  );
}

class _SignIn extends StatefulWidget {
  const _SignIn({required this.identity, required this.staging});
  final bool staging;
  final IdentityGateway identity;
  @override
  State<_SignIn> createState() => _SignInState();
}

class _SignInState extends State<_SignIn> {
  final email = TextEditingController();
  final password = TextEditingController();
  bool busy = false;
  String? error;

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> signIn() async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await widget.identity.signIn(email.text.trim(), password.text);
    } on Exception {
      if (mounted) {
        setState(
          () => error = widget.staging
              ? 'Staging sign-in failed. Check your operator-provisioned account.'
              : 'Local sign-in failed. Check the test account and emulator.',
        );
      }
    } finally {
      if (mounted) {
        password.clear();
        setState(() => busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) => EaZyPanel(
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          widget.staging ? 'Staging sign-in' : 'Emulator sign-in',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 12),
        Text(
          widget.staging
              ? 'Use an operator-provisioned Owner or Tenant account. Finance and physical control are unavailable.'
              : 'Use a local test account for properties, monitoring and simulated wallets. Physical control is unavailable.',
        ),
        const SizedBox(height: 16),
        TextField(
          controller: email,
          keyboardType: TextInputType.emailAddress,
          decoration: InputDecoration(
            labelText: widget.staging ? 'Email' : 'Test email',
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: password,
          obscureText: true,
          enableSuggestions: false,
          autocorrect: false,
          decoration: InputDecoration(
            labelText: widget.staging ? 'Password' : 'Test password',
          ),
        ),
        const SizedBox(height: 16),
        if (error != null) Text(error!),
        FilledButton(
          onPressed: busy ? null : signIn,
          child: Text(
            busy
                ? 'Signing in…'
                : widget.staging
                ? 'Sign in'
                : 'Sign in to emulator',
          ),
        ),
      ],
    ),
  );
}

class _VerifiedIdentity extends StatefulWidget {
  const _VerifiedIdentity({
    required this.identity,
    required this.api,
    this.testAdmin = false,
    super.key,
  });
  final bool testAdmin;
  final IdentityGateway identity;
  final ApiClient api;
  @override
  State<_VerifiedIdentity> createState() => _VerifiedIdentityState();
}

class _VerifiedIdentityState extends State<_VerifiedIdentity> {
  late Future<IdentityProfile> profile;
  @override
  void initState() {
    super.initState();
    profile = observeRequest(widget.api.me());
  }

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Align(
        alignment: Alignment.centerRight,
        child: TextButton(
          onPressed: () async {
            try {
              await widget.identity.signOut();
            } on Exception {
              if (mounted) {
                setState(() {
                  profile = observeRequest(widget.api.me());
                });
              }
            }
          },
          child: const Text('Sign out'),
        ),
      ),
      Expanded(
        child: FutureBuilder<IdentityProfile>(
          future: profile,
          builder: (context, snapshot) {
            if (snapshot.hasError) {
              return ErrorView(
                message: 'Backend identity verification unavailable or account not provisioned.',
                onRetry: () => setState(() {
                  profile = observeRequest(widget.api.me());
                }),
              );
            }
            if (!snapshot.hasData) {
              return const LoadingView();
            }
            if (widget.testAdmin && !widget.api.environment.isStaging) {
              return TestAdminPage(api: widget.api);
            }
            return ManagementHome(api: widget.api, profile: snapshot.data!);
          },
        ),
      ),
    ],
  );
}
