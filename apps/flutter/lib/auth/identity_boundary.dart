import 'dart:async';

import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/states.dart';
import '../product/product_shell.dart';
import '../product/capabilities.dart';
import '../design/components.dart';
import '../design/theme.dart';
import '../wallets/wallets.dart';
import 'identity_gateway.dart';
import 'account_forms.dart';
import 'account_gateway.dart';
import 'account_session.dart';

class IdentityBoundary extends StatefulWidget {
  const IdentityBoundary({
    required this.identity,
    required this.api,
    this.testAdmin = false,
    this.initialPage = ProductPage.overview,
    super.key,
  });
  final bool testAdmin;
  final ProductPage initialPage;
  final IdentityGateway identity;
  final ApiClient api;

  @override
  State<IdentityBoundary> createState() => _IdentityBoundaryState();
}

class _IdentityBoundaryState extends State<IdentityBoundary> {
  late Stream<AppIdentity?> changes;
  @override
  void initState() {
    super.initState();
    changes = widget.identity.changes;
  }

  @override
  void didUpdateWidget(covariant IdentityBoundary oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (!identical(oldWidget.identity, widget.identity)) {
      changes = widget.identity.changes;
    }
  }

  @override
  Widget build(BuildContext context) => StreamBuilder<AppIdentity?>(
    stream: changes,
    builder: (context, snapshot) {
      if (snapshot.hasError) {
        return const ErrorView(message: 'Authentication state unavailable.');
      }
      if (snapshot.connectionState == ConnectionState.waiting) {
        return const LoadingView();
      }
      final user = snapshot.data;
      if (user == null && widget.identity is AccountIdentityGateway) {
        return AccountAccessScreen(
          identity: widget.identity as AccountIdentityGateway,
          registrationEnabled:
              widget.api.environment.accountRegistrationEnabled,
        );
      }
      if (user != null &&
          widget.identity is AccountIdentityGateway &&
          !widget.testAdmin) {
        return AccountSession(
          key: ValueKey(user.uid),
          identity: widget.identity as AccountIdentityGateway,
          api: widget.api,
          uid: user.uid,
          initialPage: widget.initialPage,
        );
      }
      if (user == null) {
        return _SignIn(
          identity: widget.identity,
          staging: widget.api.environment.isStaging,
        );
      }
      return _VerifiedIdentity(
        key: ValueKey(user.uid),
        identity: widget.identity,
        api: widget.api,
        testAdmin: widget.testAdmin,
        initialPage: widget.initialPage,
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
  bool obscure = true;
  final form = GlobalKey<FormState>();
  String? error;

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> signIn() async {
    if (busy || !form.currentState!.validate()) return;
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
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final wide = box.maxWidth >= 1000;
      final signInForm = ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 440),
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(32),
            child: Form(
              key: form,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Brand(),
                  const SizedBox(height: 32),
                  Text(
                    widget.staging ? 'Staging sign-in' : 'Emulator sign-in',
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  const SizedBox(height: 12),
                  Text(
                    widget.staging
                        ? 'Use your operator-provisioned account to access your workspace.'
                        : 'Use a local test account for properties, monitoring and simulated wallets.',
                    style: const TextStyle(color: EaZyColors.ink2, height: 1.5),
                  ),
                  const SizedBox(height: 24),
                  TextFormField(
                    controller: email,
                    enabled: !busy,
                    keyboardType: TextInputType.emailAddress,
                    autofillHints: const [AutofillHints.username],
                    decoration: InputDecoration(
                      labelText: widget.staging ? 'Email' : 'Test email',
                    ),
                    validator: (text) =>
                        text == null ||
                            !RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
                                .hasMatch(text.trim())
                        ? 'Enter a valid email address.'
                        : null,
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: password,
                    enabled: !busy,
                    obscureText: obscure,
                    enableSuggestions: false,
                    autocorrect: false,
                    autofillHints: const [AutofillHints.password],
                    decoration: InputDecoration(
                      labelText: widget.staging ? 'Password' : 'Test password',
                      suffixIcon: IconButton(
                        onPressed: () => setState(() => obscure = !obscure),
                        tooltip: obscure ? 'Show password' : 'Hide password',
                        icon: Icon(
                          obscure
                              ? Icons.visibility_outlined
                              : Icons.visibility_off_outlined,
                        ),
                      ),
                    ),
                    validator: (text) => text == null || text.isEmpty
                        ? 'Enter your password.'
                        : null,
                    onFieldSubmitted: (_) => signIn(),
                  ),
                  const SizedBox(height: 24),
                  if (error != null) ...[
                    Semantics(
                      liveRegion: true,
                      child: Text(
                        error!,
                        style: const TextStyle(color: EaZyColors.danger),
                      ),
                    ),
                    const SizedBox(height: 16),
                  ],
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
                  const SizedBox(height: 16),
                  TextButton(
                    onPressed: () => explainFeature(
                      context,
                      'Get account access',
                      'Accounts and recovery are managed by your project operator. Public registration and role assignment are not available. Use a separate account for each role.',
                    ),
                    child: const Text('Get account access'),
                  ),
                  const Divider(height: 32),
                  StatusPill(
                    widget.staging
                        ? 'Staging · finance disabled'
                        : 'Local · test accounts only',
                    icon: Icons.lock_outline,
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Physical control is unavailable. Your role and property access are verified by the backend.',
                    style: TextStyle(
                      fontSize: 13,
                      color: EaZyColors.ink2,
                      height: 1.5,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
      return SingleChildScrollView(
        padding: EdgeInsets.all(wide ? 48 : 16),
        child: ConstrainedBox(
          constraints: BoxConstraints(
            minHeight: (box.maxHeight - (wide ? 96 : 32)).clamp(
              0,
              double.infinity,
            ),
          ),
          child: Center(
            child: wide
                ? Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Expanded(
                        child: Padding(
                          padding: const EdgeInsets.only(right: 64),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const StatusPill(
                                'Owner & Tenant workspaces',
                                icon: Icons.bolt_outlined,
                              ),
                              const SizedBox(height: 32),
                              Text(
                                'Your properties.\nYour energy, in view.',
                                style: Theme.of(context).textTheme.displaySmall
                                    ?.copyWith(
                                      height: 1.1,
                                      letterSpacing: -1.5,
                                    ),
                              ),
                              const SizedBox(height: 24),
                              const Text(
                                'A shared view of property access, monitoring points and observed electricity usage.',
                                style: TextStyle(
                                  fontSize: 18,
                                  height: 1.6,
                                  color: EaZyColors.ink2,
                                ),
                              ),
                              const SizedBox(height: 32),
                              const Notice(
                                'Access follows your approved role and current tenancy. No physical measurement or real payment is implied.',
                              ),
                            ],
                          ),
                        ),
                      ),
                      signInForm,
                    ],
                  )
                : signInForm,
          ),
        ),
      );
    },
  );
}

class _VerifiedIdentity extends StatefulWidget {
  const _VerifiedIdentity({
    required this.identity,
    required this.api,
    this.testAdmin = false,
    this.initialPage = ProductPage.overview,
    super.key,
  });
  final bool testAdmin;
  final ProductPage initialPage;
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
  Widget build(BuildContext context) => FutureBuilder<IdentityProfile>(
    future: profile,
    builder: (context, snapshot) {
      if (snapshot.connectionState != ConnectionState.done) {
        return const LoadingView();
      }
      if (snapshot.hasError) {
        return Column(
          children: [
            Expanded(
              child: ErrorView(
                message: 'Backend identity verification unavailable or account not provisioned.',
                onRetry: () => setState(() {
                  profile = observeRequest(widget.api.me());
                }),
              ),
            ),
            TextButton(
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
          ],
        );
      }
      if (widget.testAdmin && !widget.api.environment.isStaging) {
        return Navigator(
          onGenerateRoute: (_) => MaterialPageRoute<void>(
            builder: (_) => TestAdminPage(api: widget.api),
          ),
        );
      }
      return ProductSession(
        identity: widget.identity,
        api: widget.api,
        profile: snapshot.data!,
        initialPage: widget.initialPage,
      );
    },
  );
}
