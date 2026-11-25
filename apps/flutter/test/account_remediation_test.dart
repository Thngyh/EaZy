import 'dart:convert';

import 'package:eazy/auth/account_gateway.dart';
import 'package:eazy/auth/identity_boundary.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/product/product_shell.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'account_test.dart' show host, tapText, viewport;
import 'account_ui_support.dart';

void main() {
  testWidgets(
    'a conflicting in-memory choice cannot silently follow a different permanent intent',
    (tester) async {
      final identity = AccountFixture()
        ..current = const AppIdentity('account-person')
        ..verified = true
        ..savedRole = 'OWNER'
        ..draft = const RegistrationDraft(
          username: 'a_profile',
          role: 'TENANT',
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
      expect(find.text('Check your account'), findsOneWidget);
      expect(find.text('Confirm account type'), findsNothing);
      expect(requests.every((r) => r.method == 'GET'), isTrue);
    },
  );
  testWidgets(
    'reopened app restores saved OWNER without an in-memory draft or selectable replacement',
    (tester) async {
      viewport(tester, 1280);
      final identity = AccountFixture()
        ..current = const AppIdentity('account-person')
        ..verified = true
        ..savedRole = 'OWNER';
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
      expect(identity.registrationDraft, isNull);
      final dropdown = tester.widget<DropdownButtonFormField<String>>(
        find.byType(DropdownButtonFormField<String>),
      );
      expect(dropdown.initialValue, 'OWNER');
      expect(dropdown.onChanged, isNull);
      await tester.ensureVisible(find.byType(CheckboxListTile));
      await tester.tap(find.byType(CheckboxListTile));
      await tapText(tester, 'Confirm account type');
      final post = requests.singleWhere(
        (r) => r.url.path.endsWith('/onboarding'),
      );
      expect((jsonDecode(post.body) as Map)['role'], 'OWNER');
      expect(
        tester.widget<ProductSession>(find.byType(ProductSession)).profile.role,
        'OWNER',
      );
      await identity.signOut();
      await tester.pumpAndSettle();
      await identity.signIn('account@eazy.test', 'synthetic-password');
      await tester.pumpAndSettle();
      expect(
        tester.widget<ProductSession>(find.byType(ProductSession)).profile.role,
        'OWNER',
      );
    },
  );
  testWidgets(
    'fresh signup saves initial role before verification and reopens from server intent',
    (tester) async {
      final identity = AccountFixture()
        ..current = const AppIdentity('account-person')
        ..savedRole = null
        ..draft = const RegistrationDraft(
          username: 'Nur Aisyah',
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
        requests.singleWhere((r) => r.method == 'POST').url.path,
        '/api/v1/account/registration-draft',
      );
      expect(identity.savedRole, 'OWNER');
      expect(identity.role, isNull);
      expect(find.text('Verify your email'), findsOneWidget);
      identity.draft = null;
      identity.verified = true;
      await tapText(tester, 'I have verified my email');
      final dropdown = tester.widget<DropdownButtonFormField<String>>(
        find.byType(DropdownButtonFormField<String>),
      );
      expect(dropdown.initialValue, 'OWNER');
      expect(dropdown.onChanged, isNull);
    },
  );
  testWidgets(
    'missing signup intent blocks a silent default or permanent role submission',
    (tester) async {
      final identity = AccountFixture()
        ..current = const AppIdentity('account-person')
        ..verified = true
        ..savedRole = null;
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
      expect(find.byType(DropdownButtonFormField<String>), findsNothing);
      expect(find.text('Confirm account type'), findsNothing);
      expect(
        find.textContaining('No account type has been selected for you'),
        findsOneWidget,
      );
      expect(requests.every((r) => r.method == 'GET'), isTrue);
    },
  );
  testWidgets(
    'generic approved legacy account starts with no preselected role',
    (tester) async {
      final identity = AccountFixture()
        ..current = const AppIdentity('account-person')
        ..verified = true
        ..savedRole = null
        ..legacyApproved = true;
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
        tester
            .widget<DropdownButtonFormField<String>>(
              find.byType(DropdownButtonFormField<String>),
            )
            .initialValue,
        isNull,
      );
      await tapText(tester, 'Confirm account type');
      expect(
        find.text('Select your first account type explicitly.'),
        findsOneWidget,
      );
      expect(requests.every((r) => r.method == 'GET'), isTrue);
    },
  );
  test('English display-name policy accepts Malaysian name punctuation and rejects unapproved scripts/controls', () {
    for (final name in [
      "Nur Aisyah binti Ahmad",
      "S. Kumar A/L Raj",
      "Anne-Marie O'Connor",
      'Ali @ Abdullah',
      'Lee (Ahmad)',
      'old_profile-9',
    ]) {
      expect(usernameProblem(name), isNull, reason: name);
    }
    for (final name in [
      '王小明',
      'அருண்',
      'عائشة',
      ' Ali',
      'Ali ',
      'Ali\nAhmad',
      'Ali\u202eAhmad',
      'Ali\u200bAhmad',
      '<script>',
      'a' * 33,
      'ab',
      '...',
    ]) {
      expect(usernameProblem(name), isNotNull, reason: name);
    }
  });
}
