import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/states.dart';
import '../product/capabilities.dart';
import '../product/product_shell.dart';
import 'account_api.dart';
import 'account_forms.dart';
import 'account_gateway.dart';

class AccountSession extends StatefulWidget {
  const AccountSession({
    required this.identity,
    required this.api,
    required this.uid,
    this.initialPage = ProductPage.overview,
    super.key,
  });
  final AccountIdentityGateway identity;
  final ApiClient api;
  final String uid;
  final ProductPage initialPage;
  @override
  State<AccountSession> createState() => _AccountSessionState();
}

class _ResolvedAccount {
  const _ResolvedAccount(this.account, this.profile, this.verificationNotice);
  final AccountState account;
  final IdentityProfile? profile;
  final String? verificationNotice;
}

class _AccountSessionState extends State<AccountSession> {
  late Future<_ResolvedAccount> pending;
  bool _initialVerificationAttempted = false;
  @override
  void initState() {
    super.initState();
    pending = observeRequest(load());
  }

  Future<_ResolvedAccount> load() async {
    final service = AccountApi(widget.api);
    var account = await service.status();
    if (account.uid != widget.uid) {
      throw const ApiFailure('Account identity does not match.', status: 401);
    }
    var draft = await widget.identity.draftFor(widget.uid);
    if (account.state == 'registration_intent_pending' &&
        account.reservedRole != null &&
        account.username != null) {
      // A response/process loss may leave a durable pending choice. Resume that
      // exact server value; never ask the user to invent another one.
      draft ??= RegistrationDraft(
        username: account.username!,
        role: account.reservedRole!,
        phone: account.phone,
      );
    }
    if (account.role == null &&
        draft != null &&
        account.reservedRole != null &&
        account.reservedRole != draft.role) {
      throw const ApiFailure(
        'The saved registration choice differs. Contact support before continuing.',
        code: 'ROLE_LOCKED',
        status: 409,
      );
    }
    if (account.role == null &&
        draft != null &&
        (account.reservedRole == null ||
            account.state == 'registration_intent_pending')) {
      account = await service.saveDraft(draft);
      if (account.uid != widget.uid || account.reservedRole != draft.role) {
        throw const ApiFailure(
          'Registration selection could not be confirmed.',
        );
      }
    }
    String? verificationNotice;
    if (account.role == null &&
        !account.emailVerified &&
        account.intentConfirmed &&
        draft != null &&
        !_initialVerificationAttempted) {
      _initialVerificationAttempted = true;
      try {
        await widget.identity.sendVerification();
      } on AccountFailure catch (failure) {
        verificationNotice = failure.message;
      } on Exception {
        verificationNotice = 'Account choice saved. Request a verification email when connected.';
      }
    }
    final profile = account.role == null || account.state != 'ready'
        ? null
        : await widget.api.me();
    if (profile != null &&
        (profile.uid != account.uid || profile.role != account.role)) {
      throw const ApiFailure(
        'Account access changed. Sign in again.',
        status: 403,
      );
    }
    return _ResolvedAccount(account, profile, verificationNotice);
  }

  Future<void> refresh() async {
    if (!mounted) return;
    final request = observeRequest(load());
    setState(() {
      pending = request;
    });
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<_ResolvedAccount>(
    future: pending,
    builder: (context, snapshot) {
      if (snapshot.connectionState != ConnectionState.done) {
        return const LoadingView();
      }
      if (snapshot.hasError) {
        return AuthFrame(
          title: 'Check your account',
          description: 'Your account and access could not be verified.',
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              AccountMessage(accountRequestError(snapshot.error!), error: true),
              FilledButton(onPressed: refresh, child: const Text('Try again')),
              TextButton(
                onPressed: () async {
                  try {
                    await widget.identity.signOut();
                  } on Exception {
                    if (mounted) await refresh();
                  }
                },
                child: const Text('Sign out'),
              ),
            ],
          ),
        );
      }
      final result = snapshot.data!;
      if (result.profile != null) {
        widget.identity.clearRegistrationDraft();
        return ProductSession(
          identity: widget.identity,
          api: widget.api,
          profile: result.profile!,
          initialPage: widget.initialPage,
        );
      }
      return FinishAccountScreen(
        key: ValueKey(
          '${result.account.uid}:${result.account.emailVerified}:${result.account.state}:${result.account.reservedRole}',
        ),
        identity: widget.identity,
        api: AccountApi(widget.api),
        account: result.account,
        onChanged: refresh,
        initialNotice: result.verificationNotice,
      );
    },
  );
}

class FinishAccountScreen extends StatefulWidget {
  const FinishAccountScreen({
    required this.identity,
    required this.api,
    required this.account,
    required this.onChanged,
    this.initialNotice,
    super.key,
  });
  final AccountIdentityGateway identity;
  final AccountApi api;
  final AccountState account;
  final Future<void> Function() onChanged;
  final String? initialNotice;
  @override
  State<FinishAccountScreen> createState() => _FinishAccountScreenState();
}

class _FinishAccountScreenState extends State<FinishAccountScreen> {
  final form = GlobalKey<FormState>();
  final username = TextEditingController();
  final phone = TextEditingController();
  String? role;
  bool acknowledged = false;
  bool busy = false;
  String? error;
  String? notice;
  String? consentError;
  @override
  void initState() {
    super.initState();
    final draft = widget.identity.registrationDraft;
    username.text = widget.account.username ?? draft?.username ?? '';
    phone.text = widget.account.phone ?? draft?.phone ?? '';
    role = widget.account.reservedRole ?? draft?.role;
    notice = widget.initialNotice;
  }

  @override
  void dispose() {
    username.dispose();
    phone.dispose();
    super.dispose();
  }

  Future<void> action(Future<void> Function() operation) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = notice = null;
    });
    try {
      await operation();
    } on AccountFailure catch (failure) {
      if (mounted) setState(() => error = failure.message);
    } on Exception catch (failure) {
      if (mounted) setState(() => error = accountRequestError(failure));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> submit() async {
    if (busy) return;
    if (!form.currentState!.validate()) return;
    if (!acknowledged) {
      setState(() => consentError = 'Read and acknowledge both draft notices.');
      return;
    }
    await action(() async {
      try {
        if (widget.account.reservedRole == null) {
          if (!widget.account.legacyApproved || role == null) {
            throw const ApiFailure(
              'The original registration choice is missing. Contact support.',
            );
          }
          await widget.api.saveDraft(
            RegistrationDraft(
              username: username.text,
              phone: phone.text.isEmpty ? null : phone.text,
              role: role!,
            ),
          );
        }
        await widget.api.onboard(
          username: username.text,
          phone: phone.text.isEmpty ? null : phone.text,
          role: role!,
          acknowledged: acknowledged,
        );
        await widget.identity.reloadAccount(); // Refresh claim propagation, never trust chosen role.
        await widget.onChanged();
      } on ApiFailure {
        // A lost response may follow a committed role assignment. Keep the same
        // Firebase account and read its authoritative state before another submit.
        await widget.onChanged();
        rethrow;
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final verified = widget.account.emailVerified;
    final locked = !{
      'role_required',
      'retryable',
    }.contains(widget.account.state);
    final missingDraft =
        widget.account.role == null &&
        widget.account.reservedRole == null &&
        !widget.account.legacyApproved;
    final intentBlocked =
        widget.account.state == 'registration_intent_review' ||
        widget.account.state == 'registration_intent_pending';
    return AuthFrame(
      title: verified ? 'Finish your account setup' : 'Verify your email',
      description: verified
          ? 'Confirm your saved account type. Property and tenancy access still require their own approval.'
          : 'Verify your email before completing setup. Your saved registration choice cannot be changed. If needed, request another email.',
      child: Form(
        key: form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (widget.account.email != null)
              SelectableText(widget.account.email!),
            const SizedBox(height: 16),
            if (intentBlocked) ...[
              const AccountMessage(
                'Your original registration choice could not be confirmed before verification. Contact support. Do not create another account or choose a different role.',
                error: true,
              ),
            ] else if (missingDraft) ...[
              const AccountMessage(
                'Your original registration choice could not be recovered. No account type has been selected for you. Contact support before continuing.',
                error: true,
              ),
            ] else if (!verified) ...[
              FilledButton(
                onPressed: busy
                    ? null
                    : () => action(() async {
                        await widget.identity.sendVerification();
                        if (mounted) {
                          setState(
                            () => notice = 'Verification email requested. Check your inbox and spam folder.',
                          );
                        }
                      }),
                child: Text(
                  busy ? 'Please wait…' : 'Resend verification email',
                ),
              ),
              const SizedBox(height: 8),
              OutlinedButton(
                onPressed: busy
                    ? null
                    : () => action(() async {
                        await widget.identity.reloadAccount();
                        await widget.onChanged();
                      }),
                child: const Text('I have verified my email'),
              ),
            ] else if (locked) ...[
              const AccountMessage(
                'Your initial role request is being processed or needs operator review. Do not create another account or choose a different role.',
              ),
            ] else ...[
              TextFormField(
                controller: username,
                enabled: !busy,
                decoration: const InputDecoration(labelText: 'Display name'),
                validator: usernameProblem,
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: phone,
                enabled: !busy,
                keyboardType: TextInputType.phone,
                decoration: const InputDecoration(
                  labelText: 'Phone number (optional)',
                ),
                validator: phoneProblem,
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                initialValue: role,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Account type'),
                validator: (value) => value == null
                    ? 'Select your first account type explicitly.'
                    : null,
                items: const [
                  DropdownMenuItem(value: 'OWNER', child: Text('OWNER')),
                  DropdownMenuItem(value: 'TENANT', child: Text('TENANT')),
                ],
                onChanged: busy || widget.account.reservedRole != null
                    ? null
                    : (value) => setState(() => role = value!),
              ),
              const SizedBox(height: 16),
              DraftAcknowledgement(
                value: acknowledged,
                error: consentError,
                onChanged: busy
                    ? null
                    : (value) => setState(() {
                        acknowledged = value;
                        consentError = null;
                      }),
              ),
              if (!widget.account.available)
                const AccountMessage(
                  'Account setup is not enabled yet. Your account has been kept; contact the operator.',
                ),
              const SizedBox(height: 16),
              FilledButton(
                onPressed: busy || !widget.account.available ? null : submit,
                child: Text(
                  busy ? 'Completing setup…' : 'Confirm account type',
                ),
              ),
            ],
            if (error != null) AccountMessage(error!, error: true),
            if (notice != null) AccountMessage(notice!),
            if (verified || intentBlocked || missingDraft) ...[
              const SizedBox(height: 8),
              OutlinedButton(
                onPressed: busy
                    ? null
                    : () => action(() async {
                        await widget.identity.reloadAccount();
                        await widget.onChanged();
                      }),
                child: const Text('Check account status'),
              ),
            ],
            const SizedBox(height: 8),
            TextButton(
              onPressed: busy ? null : () => action(widget.identity.signOut),
              child: const Text('Sign out'),
            ),
          ],
        ),
      ),
    );
  }
}
