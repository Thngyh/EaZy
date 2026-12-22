import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import 'account_api.dart';
import 'account_forms.dart';
import 'account_gateway.dart';

Widget profileAvatar(String? photo, String? name, {double radius = 24}) {
  final fallback = CircleAvatar(
    radius: radius,
    child: Text(name?.isNotEmpty == true ? name![0].toUpperCase() : 'T'),
  );
  if (photo == null || photo.isEmpty) return fallback;
  try {
    return ClipOval(
      child: Image.memory(
        base64Decode(photo),
        width: radius * 2,
        height: radius * 2,
        fit: BoxFit.cover,
        errorBuilder: (_, _, _) => fallback,
      ),
    );
  } on FormatException {
    return fallback;
  }
}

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
  String? gender, birthDate, avatar;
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
      gender = result.gender;
      birthDate = result.birthDate;
      avatar = result.avatar;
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
        gender: gender,
        birthDate: birthDate,
        avatar: avatar,
      );
      if (mounted) {
        setState(() {
          account = result;
          notice = 'Profile saved.';
        });
      }
    });
  }

  Future<void> choosePhoto() => action(() async {
    final photo = await ImagePicker().pickImage(
      source: ImageSource.gallery,
      maxWidth: 384,
      maxHeight: 384,
      imageQuality: 80,
    );
    if (photo == null) return;
    final bytes = await photo.readAsBytes();
    if (bytes.length > 300000) {
      throw const AccountFailure(
        'PHOTO_TOO_LARGE',
        'Please select a smaller JPEG or PNG photo.',
      );
    }
    if (mounted) setState(() => avatar = base64Encode(bytes));
  });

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
        Card(
          child: Padding(
            padding: const EdgeInsets.all(20),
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
                    Center(
                      child: profileAvatar(avatar, username.text, radius: 48),
                    ),
                    Center(
                      child: TextButton(
                        onPressed: busy ? null : choosePhoto,
                        child: const Text('Change photo'),
                      ),
                    ),
                    if (avatar != null)
                      Center(
                        child: TextButton(
                          onPressed: busy
                              ? null
                              : () => setState(() => avatar = null),
                          child: const Text('Remove photo'),
                        ),
                      ),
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
                                    () => notice =
                                        'Verification email requested.',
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
                      key: ValueKey(account!.email),
                      initialValue: account!.email ?? '',
                      enabled: false,
                      decoration: const InputDecoration(labelText: 'Email'),
                    ),
                    const SizedBox(height: 16),
                    TextFormField(
                      controller: phone,
                      enabled: !busy,
                      keyboardType: TextInputType.phone,
                      decoration: const InputDecoration(
                        labelText: 'Phone number (optional)',
                        helperText:
                            'Contact only; not a verified phone number.',
                      ),
                      validator: phoneProblem,
                    ),
                    const SizedBox(height: 16),
                    DropdownButtonFormField<String>(
                      isExpanded: true,
                      key: ValueKey('gender-$gender'),
                      initialValue: gender,
                      decoration: const InputDecoration(labelText: 'Gender'),
                      items: const [
                        DropdownMenuItem(
                          value: 'FEMALE',
                          child: Text('Female'),
                        ),
                        DropdownMenuItem(value: 'MALE', child: Text('Male')),
                        DropdownMenuItem(
                          value: 'PREFER_NOT_TO_SAY',
                          child: Text('Prefer not to say'),
                        ),
                      ],
                      onChanged: busy
                          ? null
                          : (value) => setState(() => gender = value),
                    ),
                    const SizedBox(height: 16),
                    OutlinedButton.icon(
                      icon: const Icon(Icons.calendar_today_outlined),
                      label: Text(
                        birthDate == null
                            ? 'Date of birth'
                            : 'Date of birth: $birthDate',
                      ),
                      onPressed: busy
                          ? null
                          : () async {
                              final date = await showDatePicker(
                                context: context,
                                initialDate:
                                    DateTime.tryParse(birthDate ?? '') ??
                                    DateTime(2000),
                                firstDate: DateTime(1900),
                                lastDate: DateTime.now(),
                              );
                              if (date != null && mounted) {
                                setState(
                                  () => birthDate = date
                                      .toIso8601String()
                                      .split('T')
                                      .first,
                                );
                              }
                            },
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
