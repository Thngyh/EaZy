import 'dart:async';
import 'dart:convert';

import 'package:eazy/auth/account_api.dart';
import 'package:eazy/auth/account_forms.dart';
import 'package:eazy/auth/account_gateway.dart';
import 'package:eazy/auth/account_session.dart';
import 'package:eazy/auth/account_settings.dart';
import 'package:eazy/auth/identity_boundary.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/theme.dart';
import 'package:eazy/product/product_shell.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'account_ui_support.dart';
import 'staging_test.dart' show stagingValues;

Widget host(Widget child) => MaterialApp(
  theme: eazyTheme(),
  home: Scaffold(body: child),
);
void viewport(WidgetTester tester, double width) {
  tester.view.physicalSize = Size(width, 1000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

Future<void> tapText(WidgetTester tester, String text) async {
  final finder = find.text(text).last;
  await tester.ensureVisible(finder);
  await tester
      .pumpAndSettle(); // Wait for the scrolled layout before hit testing.
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

Finder field(String label) => find.widgetWithText(TextFormField, label);
Future<void> input(WidgetTester tester, String label, String value) async {
  final finder = field(label);
  await tester.ensureVisible(finder);
  await tester.enterText(finder, value);
  await tester.pump();
}

Future<void> registrationFields(WidgetTester tester) async {
  await input(tester, 'Display name', 'new_person');
  await input(tester, 'Email address', 'account@eazy.test');
  await input(tester, 'Password', 'Good-password-123');
  await input(tester, 'Confirm password', 'Good-password-123');
}

void main() {
  testWidgets('form title is an isolated level-one accessibility heading', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    try {
      final identity = AccountFixture();
      addTearDown(identity.close);
      await tester.pumpWidget(host(AccountAccessScreen(identity: identity)));
      await tapText(tester, 'Create an account');
      final data = tester
          .getSemantics(find.text('Create your account'))
          .getSemanticsData();
      expect(data.headingLevel, 1);
      expect(data.label, 'Create your account');
    } finally {
      semantics.dispose();
    }
  });
  testWidgets(
    'recovery keeps the reserved initial role read-only without granting business access',
    (tester) async {
      final identity = AccountFixture()
        ..current = const AppIdentity('account-person')
        ..verified = true;
      addTearDown(identity.close);
      final api = ApiClient(
        LocalEnvironment(name: 'test'),
        identity,
        client: accountBackend(identity),
      );
      addTearDown(api.close);
      final state = AccountState.fromJson({
        ...accountJson(identity),
        'onboarding_state': 'retryable',
        'reserved_role': 'OWNER',
      });
      await tester.pumpWidget(
        host(
          FinishAccountScreen(
            identity: identity,
            api: AccountApi(api),
            account: state,
            onChanged: () async {},
          ),
        ),
      );
      final dropdown = tester.widget<DropdownButtonFormField<String>>(
        find.byType(DropdownButtonFormField<String>),
      );
      expect(dropdown.onChanged, isNull);
      expect(find.text('OWNER'), findsOneWidget);
      expect(find.text('Your electricity, at a glance'), findsNothing);
    },
  );
  testWidgets('keyboard focus and enlarged mobile text remain accessible', (
    tester,
  ) async {
    viewport(tester, 320);
    tester.view.viewInsets = const FakeViewPadding(bottom: 280);
    addTearDown(tester.view.resetViewInsets);
    final identity = AccountFixture();
    addTearDown(identity.close);
    await tester.pumpWidget(
      MaterialApp(
        theme: eazyTheme(),
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(context)
              .copyWith(textScaler: const TextScaler.linear(1.5)),
          child: child!,
        ),
        home: Scaffold(body: AccountAccessScreen(identity: identity)),
      ),
    );
    expect(
      MediaQuery.of(tester.element(find.byType(Scaffold))).viewInsets.bottom,
      280,
    );
    expect(
      tester.getSize(find.byType(AccountAccessScreen)).height,
      lessThanOrEqualTo(720),
    );
    await tester.sendKeyEvent(LogicalKeyboardKey.tab);
    await tester.pumpAndSettle();
    final editable = tester.widget<EditableText>(
      find.descendant(
        of: field('Email address'),
        matching: find.byType(EditableText),
      ),
    );
    expect(editable.focusNode.hasFocus, isTrue);
    await tapText(tester, 'Create an account');
    await registrationFields(tester);
    await tester.ensureVisible(find.text('Create account'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });
  testWidgets('a response for another UID never opens a workspace', (
    tester,
  ) async {
    final identity = AccountFixture()
      ..current = const AppIdentity('account-person')
      ..verified = true
      ..role = 'OWNER';
    addTearDown(identity.close);
    final api = ApiClient(
      LocalEnvironment(name: 'test'),
      identity,
      client: MockClient(
        (request) async => accountResponse({
          ...accountJson(identity),
          'uid': 'another-person',
        }),
      ),
    );
    addTearDown(api.close);
    await tester.pumpWidget(
      host(IdentityBoundary(identity: identity, api: api)),
    );
    await tester.pumpAndSettle();
    expect(find.text('Check your account'), findsOneWidget);
    expect(find.text('Your electricity, at a glance'), findsNothing);
  });

  for (final width in [1440.0, 1024.0, 768.0, 390.0, 320.0]) {
    testWidgets('registration and recovery remain usable at width $width', (
      tester,
    ) async {
      viewport(tester, width);
      final identity = AccountFixture();
      addTearDown(identity.close);
      await tester.pumpWidget(host(AccountAccessScreen(identity: identity)));
      await tapText(tester, 'Create an account');
      expect(find.text('Create your account'), findsOneWidget);
      for (final label in [
        'Display name',
        'Email address',
        'Phone number (optional)',
        'Password',
        'Confirm password',
      ]) {
        expect(field(label), findsOneWidget);
      }
      await registrationFields(tester);
      await tapText(tester, 'Create account');
      expect(identity.registrations, 0);
      expect(
        find.text('Read and acknowledge both draft notices before continuing.'),
        findsOneWidget,
      );
      await tester.ensureVisible(find.byType(CheckboxListTile));
      await tester.tap(find.byType(CheckboxListTile));
      await tester.pumpAndSettle();
      await tapText(tester, 'Create account');
      expect(identity.registrations, 1);
      expect(identity.registrationDraft!.role, 'TENANT');
      expect(tester.takeException(), isNull);
      await tapText(tester, 'Back to login');
      await tapText(tester, 'Forgot password?');
      await input(tester, 'Email address', 'missing@eazy.test');
      await tapText(tester, 'Send reset email');
      expect(identity.resets, 1);
      expect(
        find.textContaining('If this email can receive account recovery'),
        findsOneWidget,
      );
      expect(tester.takeException(), isNull);
    });
  }
  testWidgets(
    'invalid weak mismatched and optional-phone fields block registration',
    (tester) async {
      final identity = AccountFixture();
      addTearDown(identity.close);
      await tester.pumpWidget(host(AccountAccessScreen(identity: identity)));
      await tapText(tester, 'Create an account');
      await input(tester, 'Display name', '<bad>');
      await input(tester, 'Email address', 'not-email');
      await input(tester, 'Phone number (optional)', 'not-phone');
      await input(tester, 'Password', 'weak');
      await input(tester, 'Confirm password', 'different');
      await tapText(tester, 'Create account');
      expect(identity.registrations, 0);
      expect(find.text('Enter a valid email address.'), findsOneWidget);
      expect(
        find.text('Use a password between 12 and 128 characters.'),
        findsOneWidget,
      );
      expect(find.text('Passwords must match.'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
  testWidgets('duplicate submit disabled and passwords cleared after failure', (
    tester,
  ) async {
    viewport(tester, 390);
    final identity = AccountFixture()..registrationPending = Completer<void>();
    addTearDown(identity.close);
    await tester.pumpWidget(host(AccountAccessScreen(identity: identity)));
    await tapText(tester, 'Create an account');
    await registrationFields(tester);
    await tester.ensureVisible(find.byType(CheckboxListTile));
    await tester.tap(find.byType(CheckboxListTile));
    await tester.pump();
    await tester.ensureVisible(find.text('Create account'));
    await tester.tap(find.text('Create account'));
    await tester.pump();
    expect(identity.registrations, 1);
    expect(
      tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
      isNull,
    );
    identity.registrationPending!.completeError(
      const AccountFailure(
        'network',
        'Connection failed. Sign in before retrying.',
      ),
    );
    await tester.pumpAndSettle();
    expect(
      find.text('Connection failed. Sign in before retrying.'),
      findsOneWidget,
    );
    expect(
      tester.widget<TextFormField>(field('Password')).controller!.text,
      isEmpty,
    );
    expect(
      tester.widget<TextFormField>(field('Confirm password')).controller!.text,
      isEmpty,
    );
  });
  testWidgets(
    'draft legal notices are explicit and do not claim final legal approval',
    (tester) async {
      final identity = AccountFixture();
      addTearDown(identity.close);
      await tester.pumpWidget(host(AccountAccessScreen(identity: identity)));
      await tapText(tester, 'Create an account');
      await tapText(tester, 'Terms of Service — draft');
      expect(
        find.textContaining('not been approved for public use'),
        findsOneWidget,
      );
      await tapText(tester, 'Close notice');
      await tapText(tester, 'Privacy Policy — draft');
      expect(
        find.textContaining('not been approved for public use'),
        findsOneWidget,
      );
    },
  );
  testWidgets(
    'Staging registration disabled until explicit operator enablement',
    (tester) async {
      final identity = AccountFixture();
      addTearDown(identity.close);
      await tester.pumpWidget(
        host(
          AccountAccessScreen(identity: identity, registrationEnabled: false),
        ),
      );
      await tapText(tester, 'Create an account');
      expect(
        tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
        isNull,
      );
      expect(
        find.textContaining('Registration will open after operator approval'),
        findsOneWidget,
      );
      expect(identity.registrations, 0);
    },
  );
  for (final role in ['OWNER', 'TENANT']) {
    testWidgets(
      '$role dashboard is resolved from Backend and logout clears the subtree',
      (tester) async {
        viewport(tester, 1280);
        final identity = AccountFixture()
          ..current = const AppIdentity('account-person')
          ..verified = true
          ..role = role;
        identity.draft = const RegistrationDraft(
          username: 'unused_hint',
          role: 'OWNER',
        );
        addTearDown(identity.close);
        final requests = <http.Request>[];
        final api = ApiClient(
          LocalEnvironment(name: 'test'),
          identity,
          client: accountBackend(identity, requests: requests),
        );
        addTearDown(api.close);
        await tester.pumpWidget(
          host(IdentityBoundary(identity: identity, api: api)),
        );
        await tester.pumpAndSettle();
        expect(
          find.text(
            role == 'OWNER'
                ? 'Your electricity, at a glance'
                : 'Join your Property',
          ),
          findsWidgets,
        );
        expect(identity.registrationDraft, isNull);
        await identity.signOut();
        await tester.pumpAndSettle();
        expect(find.text('Sign in to EaZy'), findsOneWidget);
        expect(
          find.text(
            role == 'OWNER'
                ? 'Your electricity, at a glance'
                : 'Join your Property',
          ),
          findsNothing,
        );
        expect(
          requests.any((request) => request.url.path == '/api/v1/me'),
          isTrue,
        );
      },
    );
  }
  testWidgets(
    'unverified account can resend and refresh but cannot select a role',
    (tester) async {
      final identity = AccountFixture()
        ..current = const AppIdentity('account-person');
      addTearDown(identity.close);
      final api = ApiClient(
        LocalEnvironment(name: 'test'),
        identity,
        client: accountBackend(identity),
      );
      addTearDown(api.close);
      await tester.pumpWidget(
        host(IdentityBoundary(identity: identity, api: api)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Verify your email'), findsOneWidget);
      expect(find.text('Confirm account type'), findsNothing);
      await tapText(tester, 'Resend verification email');
      expect(identity.sends, 1);
      identity.verified = true;
      await tapText(tester, 'I have verified my email');
      expect(identity.reloads, 1);
      expect(find.text('Finish your account setup'), findsOneWidget);
    },
  );
  testWidgets(
    'onboarding posts only self-profile choice and acknowledgement then refreshes claims',
    (tester) async {
      viewport(tester, 1280);
      final identity = AccountFixture()
        ..current = const AppIdentity('account-person')
        ..verified = true;
      addTearDown(identity.close);
      final requests = <http.Request>[];
      final api = ApiClient(
        LocalEnvironment(name: 'test'),
        identity,
        client: accountBackend(identity, requests: requests),
      );
      addTearDown(api.close);
      await tester.pumpWidget(
        host(IdentityBoundary(identity: identity, api: api)),
      );
      await tester.pumpAndSettle();
      await input(tester, 'Display name', 'finished_name');
      await tester.ensureVisible(find.byType(CheckboxListTile));
      await tester.tap(find.byType(CheckboxListTile));
      await tester.pump();
      await tapText(tester, 'Confirm account type');
      final post = requests.singleWhere(
        (r) => r.url.path.endsWith('/onboarding'),
      );
      final payload = jsonDecode(post.body) as Map;
      expect(payload.keys.toSet(), {
        'username',
        'phone',
        'role',
        'acknowledged',
        'legal_version',
      });
      expect(identity.reloads, 1);
      expect(find.text('Join your Property'), findsWidgets);
      expect(
        tester.widget<ProductSession>(find.byType(ProductSession)).profile.role,
        'TENANT',
      );
    },
  );
  testWidgets('pending onboarding has no enabled role reassignment control', (
    tester,
  ) async {
    final identity = AccountFixture()
      ..current = const AppIdentity('account-person')
      ..verified = true;
    addTearDown(identity.close);
    final api = ApiClient(
      LocalEnvironment(name: 'test'),
      identity,
      client: accountBackend(identity),
    );
    addTearDown(api.close);
    final state = AccountState.fromJson({
      ...accountJson(identity),
      'onboarding_state': 'uncertain',
    });
    await tester.pumpWidget(
      host(
        FinishAccountScreen(
          identity: identity,
          api: AccountApi(api),
          account: state,
          onChanged: () async {},
        ),
      ),
    );
    expect(find.byType(DropdownButtonFormField<String>), findsNothing);
    expect(find.text('Confirm account type'), findsNothing);
    expect(find.text('Check account status'), findsOneWidget);
  });
  testWidgets('profile save and password change use distinct safe boundaries', (
    tester,
  ) async {
    viewport(tester, 390);
    final identity = AccountFixture()
      ..current = const AppIdentity('account-person')
      ..verified = true
      ..role = 'OWNER';
    addTearDown(identity.close);
    final requests = <http.Request>[];
    final api = ApiClient(
      LocalEnvironment(name: 'test'),
      identity,
      client: accountBackend(identity, requests: requests),
    );
    addTearDown(api.close);
    await tester.pumpWidget(
      host(
        SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: AccountSettings(api: api, identity: identity),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await input(tester, 'Display name', 'updated_person');
    await tapText(tester, 'Save profile');
    final patch = requests.singleWhere((r) => r.method == 'PATCH');
    expect((jsonDecode(patch.body) as Map).keys.toSet(), {
      'username',
      'phone',
      'revision',
    });
    expect(find.text('Profile saved.'), findsOneWidget);
    await input(tester, 'Current password', 'old-test-password');
    await input(tester, 'New password', 'new-test-password-123');
    await input(tester, 'Confirm new password', 'new-test-password-123');
    await tapText(tester, 'Change password');
    expect(identity.changesMade, 1);
    expect(
      tester.widget<TextFormField>(field('Current password')).controller!.text,
      isEmpty,
    );
    expect(
      tester.widget<TextFormField>(field('New password')).controller!.text,
      isEmpty,
    );
    expect(requests.every((r) => !r.body.contains('password')), isTrue);
  });
  test('Staging registration flag is explicit, target-bound and production is refused', () {
    expect(
      StagingEnvironment(stagingValues()).accountRegistrationEnabled,
      isFalse,
    );
    expect(
      () => StagingEnvironment({
        ...stagingValues(),
        'EAZY_ACCOUNT_REGISTRATION_ENABLED': 'true',
      }),
      throwsArgumentError,
    );
    expect(
      () => StagingEnvironment({
        ...stagingValues(),
        'FIREBASE_PROJECT_ID': 'eazy-1d9af',
        'EAZY_STAGING_PROJECT_ID': 'eazy-1d9af',
      }),
      throwsArgumentError,
    );
    expect(passwordProblem('alllettersonly'), isNotNull);
    expect(phoneProblem('+60123456789'), isNull);
  });
}
