import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import 'account_api.dart';
import 'account_forms.dart';
import 'account_gateway.dart';

class AccountSettings extends StatefulWidget {
  const AccountSettings({
    required this.api,
    required this.identity,
    this.section = 'all',
    super.key,
  });
  final ApiClient api;
  final String section;
  final AccountIdentityGateway identity;
  @override
  State<AccountSettings> createState() => _AccountSettingsState();
}

class _AccountSettingsState extends State<AccountSettings> {
  final profileForm = GlobalKey<FormState>();
  final passwordForm = GlobalKey<FormState>();
  final username = TextEditingController();
  final phone = TextEditingController();
  final currentPassword = TextEditingController();
  final newPassword = TextEditingController();
  final confirm = TextEditingController();
  AccountState? account;
  String? error;
  String? notice;
  bool busy = false;
  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    for (final c in [username, phone, currentPassword, newPassword, confirm]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> action(Future<void> Function() work) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = notice = null;
    });
    try {
      await work();
    } on AccountFailure catch (failure) {
      if (mounted) setState(() => error = failure.message);
    } on Exception catch (failure) {
      if (mounted) setState(() => error = accountRequestError(failure));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> load() => action(() async {
    final result = await AccountApi(widget.api).status();
    if (!mounted) return;
    setState(() {
      account = result;
      username.text = result.username ?? '';
      phone.text = result.phone ?? '';
    });
  });
  Future<void> save() async {
    if (busy || account == null || !profileForm.currentState!.validate()) {
      return;
    }
    await action(() async {
      final result = await AccountApi(widget.api).saveProfile(
        username: username.text,
        phone: phone.text.isEmpty ? null : phone.text,
        revision: account!.revision,
      );
      if (mounted) {
        setState(() {
          account = result;
          notice = 'Profile saved.';
        });
      }
    });
  }

  Future<void> changePassword() async {
    if (busy || !passwordForm.currentState!.validate()) return;
    try {
      await action(() async {
        await widget.identity.changePassword(
          currentPassword.text,
          newPassword.text,
        );
        if (mounted) {
          setState(
            () => notice = 'Password changed. Use your new password next time you sign in.',
          );
        }
      });
    } finally {
      if (mounted) {
        currentPassword.clear();
        newPassword.clear();
        confirm.clear();
      }
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      if (widget.section != 'security')
        SectionCard(
          title: 'Profile',
          icon: Icons.person_outline,
          child: Form(
            key: profileForm,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (account == null) ...[
                  if (busy) const LinearProgressIndicator(),
                  if (!busy)
                    OutlinedButton(
                      onPressed: load,
                      child: const Text('Load profile'),
                    ),
                ] else ...[
                  SelectableText(account!.email ?? 'No email address'),
                  const SizedBox(height: 12),
                  const Text('Account reference'),
                  SelectableText(account!.uid),
                  const SizedBox(height: 12),
                  Text(
                    account!.emailVerified
                        ? 'Email verified'
                        : 'Email is not verified',
                  ),
                  if (!account!.emailVerified) ...[
                    const SizedBox(height: 8),
                    OutlinedButton(
                      onPressed: busy
                          ? null
                          : () => action(() async {
                              await widget.identity.sendVerification();
                              if (mounted) {
                                setState(
                                  () =>
                                      notice = 'Verification email requested.',
                                );
                              }
                            }),
                      child: const Text('Resend verification email'),
                    ),
                  ],
                  const SizedBox(height: 20),
                  TextFormField(
                    controller: username,
                    enabled: !busy,
                    decoration: const InputDecoration(
                      labelText: 'Display name',
                    ),
                    validator: usernameProblem,
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: phone,
                    enabled: !busy,
                    keyboardType: TextInputType.phone,
                    decoration: const InputDecoration(
                      labelText: 'Phone number (optional)',
                      helperText: 'Contact only; not a verified phone number.',
                    ),
                    validator: phoneProblem,
                  ),
                  const SizedBox(height: 20),
                  FilledButton(
                    onPressed: busy || !account!.emailVerified ? null : save,
                    child: const Text('Save profile'),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton(
                    onPressed: busy ? null : load,
                    child: const Text('Reload profile'),
                  ),
                ],
              ],
            ),
          ),
        ),
      const SizedBox(height: 24),
      if (widget.section != 'profile')
        SectionCard(
          title: 'Password & recovery',
          icon: Icons.lock_outline,
          child: Form(
            key: passwordForm,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (widget.identity.passwordAccount) ...[
                  PasswordField(
                    controller: currentPassword,
                    label: 'Current password',
                    enabled: !busy,
                  ),
                  const SizedBox(height: 16),
                  PasswordField(
                    controller: newPassword,
                    label: 'New password',
                    newPassword: true,
                    enabled: !busy,
                    validator: (value) => passwordProblem(value ?? ''),
                  ),
                  const SizedBox(height: 16),
                  PasswordField(
                    controller: confirm,
                    label: 'Confirm new password',
                    newPassword: true,
                    enabled: !busy,
                    validator: (value) =>
                        value != null &&
                            value.isNotEmpty &&
                            value == newPassword.text
                        ? null
                        : 'Passwords must match.',
                  ),
                  const SizedBox(height: 20),
                  FilledButton(
                    onPressed: busy ? null : changePassword,
                    child: const Text('Change password'),
                  ),
                ] else
                  const Text(
                    'Manage your password with your sign-in provider.',
                  ),
                const SizedBox(height: 12),
                OutlinedButton(
                  onPressed: busy || account?.email == null
                      ? null
                      : () => action(() async {
                          await widget.identity.sendPasswordReset(
                            account!.email!,
                          );
                          if (mounted) {
                            setState(
                              () => notice = 'If this account can receive recovery messages, check its inbox for a reset link.',
                            );
                          }
                        }),
                  child: const Text('Send password reset email'),
                ),
              ],
            ),
          ),
        ),
      if (error != null) AccountMessage(error!, error: true),
      if (notice != null) AccountMessage(notice!),
    ],
  );
}
