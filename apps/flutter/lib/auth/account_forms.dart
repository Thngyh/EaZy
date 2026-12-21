import 'package:flutter/material.dart';

import '../design/components.dart';
import '../design/theme.dart';
import 'account_gateway.dart';

class AuthFrame extends StatelessWidget {
  const AuthFrame({
    required this.title,
    required this.description,
    required this.child,
    super.key,
  });
  final String title;
  final String description;
  final Widget child;
  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final wide = box.maxWidth >= 1000;
      final form = ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 480),
        child: Card(
          child: Padding(
            padding: EdgeInsets.all(wide ? 32 : 24),
            child: Theme(
              data: Theme.of(context).copyWith(
                inputDecorationTheme: Theme.of(context).inputDecorationTheme
                    .copyWith(errorMaxLines: 3, helperMaxLines: 3),
                textButtonTheme: TextButtonThemeData(
                  style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Brand(),
                  const SizedBox(height: 32),
                  Semantics(
                    container: true,
                    headingLevel: 1,
                    child: Text(
                      title,
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    description,
                    style: const TextStyle(
                      color: EaZyColors.ink2,
                      height: 1.5,
                      fontSize: 16,
                    ),
                  ),
                  const SizedBox(height: 24),
                  child,
                ],
              ),
            ),
          ),
        ),
      );
      return SafeArea(
        child: SingleChildScrollView(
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
                        Flexible(
                          child: ConstrainedBox(
                            constraints: const BoxConstraints(maxWidth: 480),
                            child: const Padding(
                              padding: EdgeInsets.only(right: 64),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Icon(
                                    Icons.bolt_outlined,
                                    size: 48,
                                    color: EaZyColors.goldDark,
                                  ),
                                  SizedBox(height: 24),
                                  Text(
                                    'Your properties.\nYour energy, in view.',
                                    style: TextStyle(
                                      fontSize: 44,
                                      height: 1.1,
                                      fontWeight: FontWeight.w600,
                                      letterSpacing: -1.5,
                                    ),
                                  ),
                                  SizedBox(height: 24),
                                  Text(
                                    'Property access and electricity monitoring, with separate Owner and Tenant workspaces.',
                                    style: TextStyle(
                                      fontSize: 16,
                                      height: 1.5,
                                      color: EaZyColors.ink2,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                        Flexible(child: form),
                      ],
                    )
                  : form,
            ),
          ),
        ),
      );
    },
  );
}

class AccountMessage extends StatelessWidget {
  const AccountMessage(this.message, {this.error = false, super.key});
  final String message;
  final bool error;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 12),
    child: Semantics(
      liveRegion: true,
      child: Text(
        message,
        style: TextStyle(
          color: error ? EaZyColors.danger : EaZyColors.ink2,
          height: 1.5,
        ),
      ),
    ),
  );
}

class PasswordField extends StatefulWidget {
  const PasswordField({
    required this.controller,
    required this.label,
    this.enabled = true,
    this.validator,
    this.onSubmitted,
    this.newPassword = false,
    super.key,
  });
  final TextEditingController controller;
  final String label;
  final bool enabled;
  final bool newPassword;
  final String? Function(String?)? validator;
  final VoidCallback? onSubmitted;
  @override
  State<PasswordField> createState() => _PasswordFieldState();
}

class _PasswordFieldState extends State<PasswordField> {
  bool obscure = true;
  @override
  Widget build(BuildContext context) => TextFormField(
    controller: widget.controller,
    enabled: widget.enabled,
    obscureText: obscure,
    autocorrect: false,
    enableSuggestions: false,
    autofillHints: [
      widget.newPassword ? AutofillHints.newPassword : AutofillHints.password,
    ],
    validator:
        widget.validator ??
        (value) =>
            value == null || value.isEmpty ? 'Enter your password.' : null,
    onFieldSubmitted: (_) => widget.onSubmitted?.call(),
    decoration: InputDecoration(
      labelText: widget.label,
      suffixIcon: IconButton(
        constraints: const BoxConstraints(minHeight: 48, minWidth: 48),
        tooltip: '${obscure ? 'Show' : 'Hide'} ${widget.label.toLowerCase()}',
        onPressed: widget.enabled
            ? () => setState(() => obscure = !obscure)
            : null,
        icon: Icon(
          obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined,
        ),
      ),
    ),
  );
}

void showLegalDraft(BuildContext context, {required bool privacy}) {
  showDialog<void>(
    context: context,
    builder: (context) => AlertDialog(
      title: Text(
        privacy ? 'Privacy Policy — draft' : 'Terms of Service — draft',
      ),
      content: SingleChildScrollView(
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: EaZyColors.goldPale,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: EaZyColors.goldSoft),
          ),
          child: const Text(
            'This notice has not been approved for public use. The EaZy owner must supply and approve the final legal text before public registration opens. Acknowledging this draft does not represent approval of final terms.',
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Close notice'),
        ),
      ],
    ),
  );
}

class DraftAcknowledgement extends StatelessWidget {
  const DraftAcknowledgement({
    required this.value,
    required this.onChanged,
    this.error,
    super.key,
  });
  final bool value;
  final ValueChanged<bool>? onChanged;
  final String? error;
  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      CheckboxListTile(
        contentPadding: EdgeInsets.zero,
        controlAffinity: ListTileControlAffinity.leading,
        value: value,
        onChanged: onChanged == null
            ? null
            : (value) => onChanged!(value ?? false),
        title: const Text('I have read the draft Terms and Privacy notices.'),
      ),
      Wrap(
        spacing: 8,
        children: [
          TextButton(
            onPressed: () => showLegalDraft(context, privacy: false),
            child: const Text('Terms of Service — draft'),
          ),
          TextButton(
            onPressed: () => showLegalDraft(context, privacy: true),
            child: const Text('Privacy Policy — draft'),
          ),
        ],
      ),
      if (error != null) AccountMessage(error!, error: true),
    ],
  );
}

class AccountAccessScreen extends StatefulWidget {
  const AccountAccessScreen({
    required this.identity,
    this.registrationEnabled = true,
    super.key,
  });
  final AccountIdentityGateway identity;
  final bool registrationEnabled;
  @override
  State<AccountAccessScreen> createState() => _AccountAccessScreenState();
}

class _AccountAccessScreenState extends State<AccountAccessScreen> {
  final form = GlobalKey<FormState>();
  final username = TextEditingController();
  final email = TextEditingController();
  final phone = TextEditingController();
  final password = TextEditingController();
  final confirm = TextEditingController();
  String mode = 'login';
  String role = 'TENANT';
  bool acknowledged = false;
  bool busy = false;
  String? error;
  String? notice;
  String? consentError;
  @override
  void dispose() {
    for (final controller in [username, email, phone, password, confirm]) {
      controller.dispose();
    }
    super.dispose();
  }

  void navigate(String value) {
    if (busy) return;
    setState(() {
      mode = value;
      error = notice = consentError = null;
      password.clear();
      confirm.clear();
    });
    form.currentState?.reset();
  }

  Future<void> submit() async {
    if (busy) return;
    if (mode == 'register' && !widget.registrationEnabled) return;
    final valid = form.currentState!.validate();
    if (mode == 'register' && !acknowledged) {
      setState(
        () => consentError =
            'Read and acknowledge both draft notices before continuing.',
      );
      return;
    }
    if (!valid) return;
    setState(() {
      busy = true;
      error = notice = consentError = null;
    });
    try {
      if (mode == 'login') {
        await widget.identity.signIn(email.text.trim(), password.text);
      } else if (mode == 'register') {
        await widget.identity.register(
          email.text.trim(),
          password.text,
          RegistrationDraft(
            username: username.text,
            role: role,
            phone: phone.text.isEmpty ? null : phone.text,
          ),
        );
      } else {
        await widget.identity.sendPasswordReset(email.text.trim());
        if (mounted) {
          setState(
            () => notice = 'If this email can receive account recovery messages, check its inbox for a secure password reset link.',
          );
        }
      }
    } on AccountFailure catch (failure) {
      if (mounted) setState(() => error = failure.message);
    } on Exception {
      if (mounted) {
        setState(
          () => error = 'Account service is unavailable. Check your connection and try again.',
        );
      }
    } finally {
      if (mounted) {
        password.clear();
        confirm.clear();
        setState(() => busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final registering = mode == 'register';
    final recovering = mode == 'recover';
    return AuthFrame(
      title: registering
          ? 'Create your account'
          : recovering
          ? 'Reset your password'
          : 'Sign in to EaZy',
      description: registering
          ? 'Choose your first account type. It cannot be changed after setup. Neither type is an administrator.'
          : recovering
          ? 'Enter your email to request a secure reset link. You will choose a new password using that link.'
          : 'Sign in with your email and password. Your saved role is verified by the backend.',
      child: AutofillGroup(
        child: Form(
          key: form,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (registering) ...[
                TextFormField(
                  controller: username,
                  enabled: !busy,
                  autofillHints: const [AutofillHints.nickname],
                  decoration: const InputDecoration(
                    labelText: 'Display name',
                    helperText: 'English letters and common name punctuation; not a sign-in ID.',
                  ),
                  validator: usernameProblem,
                ),
                const SizedBox(height: 16),
              ],
              TextFormField(
                controller: email,
                enabled: !busy,
                keyboardType: TextInputType.emailAddress,
                autofillHints: const [AutofillHints.email],
                decoration: const InputDecoration(labelText: 'Email address'),
                validator: emailProblem,
                onFieldSubmitted: recovering ? (_) => submit() : null,
              ),
              if (registering) ...[
                const SizedBox(height: 16),
                TextFormField(
                  controller: phone,
                  enabled: !busy,
                  keyboardType: TextInputType.phone,
                  autofillHints: const [AutofillHints.telephoneNumber],
                  decoration: const InputDecoration(
                    labelText: 'Phone number (optional)',
                    helperText:
                        'Contact only; not verified or used for sign-in.',
                  ),
                  validator: phoneProblem,
                ),
              ],
              if (!recovering) ...[
                const SizedBox(height: 16),
                PasswordField(
                  controller: password,
                  label: 'Password',
                  enabled: !busy,
                  newPassword: registering,
                  validator: registering
                      ? (value) => passwordProblem(value ?? '')
                      : null,
                  onSubmitted: registering ? null : submit,
                ),
              ],
              if (registering) ...[
                const SizedBox(height: 8),
                const Text(
                  'Use 8–12 characters, including a letter and a number.',
                ),
                const SizedBox(height: 16),
                PasswordField(
                  controller: confirm,
                  label: 'Confirm password',
                  enabled: !busy,
                  newPassword: true,
                  validator: (value) =>
                      value != null &&
                          value == password.text &&
                          value.isNotEmpty
                      ? null
                      : 'Passwords must match.',
                ),
                const SizedBox(height: 16),
                DropdownButtonFormField<String>(
                  initialValue: role,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Account type'),
                  items: const [
                    DropdownMenuItem(
                      value: 'OWNER',
                      child: Text('OWNER — manage your properties'),
                    ),
                    DropdownMenuItem(
                      value: 'TENANT',
                      child: Text('TENANT — join a tenancy'),
                    ),
                  ],
                  onChanged: busy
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
              ],
              if (registering && !widget.registrationEnabled)
                const AccountMessage(
                  'Registration will open after operator approval. Existing accounts can still sign in.',
                ),
              if (error != null) AccountMessage(error!, error: true),
              if (notice != null) AccountMessage(notice!),
              const SizedBox(height: 24),
              FilledButton(
                onPressed: busy || (registering && !widget.registrationEnabled)
                    ? null
                    : submit,
                child: Text(
                  busy
                      ? 'Please wait…'
                      : registering
                      ? 'Create account'
                      : recovering
                      ? 'Send reset email'
                      : 'Sign in',
                ),
              ),
              const SizedBox(height: 8),
              if (mode == 'login') ...[
                TextButton(
                  onPressed: busy ? null : () => navigate('recover'),
                  child: const Text('Forgot password?'),
                ),
                TextButton(
                  onPressed: busy ? null : () => navigate('register'),
                  child: const Text('Create an account'),
                ),
              ] else
                TextButton(
                  onPressed: busy ? null : () => navigate('login'),
                  child: const Text('Back to login'),
                ),
              const SizedBox(height: 16),
              const Text(
                'Sign out when using a shared device.',
                style: TextStyle(color: EaZyColors.ink2),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
